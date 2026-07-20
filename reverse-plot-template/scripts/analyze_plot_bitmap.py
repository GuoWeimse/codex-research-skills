#!/usr/bin/env python3
"""Estimate plot style parameters from a raster plot bitmap.

The script intentionally favors transparent, inspectable heuristics over fragile
computer-vision dependencies. It requires Pillow and NumPy.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def runs_from_bool(values: np.ndarray) -> list[tuple[int, int, int]]:
    runs: list[tuple[int, int, int]] = []
    idx = np.flatnonzero(values)
    if idx.size == 0:
        return runs
    start = last = int(idx[0])
    for v in idx[1:]:
        v = int(v)
        if v == last + 1:
            last = v
        else:
            runs.append((start, last, last - start + 1))
            start = last = v
    runs.append((start, last, last - start + 1))
    return runs


def bbox_from_mask(mask: np.ndarray) -> tuple[int, int, int, int] | None:
    ys, xs = np.where(mask)
    if xs.size == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def median_or_none(values: list[int]) -> float | None:
    if not values:
        return None
    return float(np.median(np.array(values)))


def detect_frame(black: np.ndarray, width: int, height: int) -> dict[str, Any]:
    row_threshold = max(20, int(width * 0.35))
    col_threshold = max(20, int(height * 0.35))

    long_rows = []
    for y in range(height):
        xs = np.flatnonzero(black[y])
        if xs.size >= row_threshold:
            long_rows.append((y, int(xs.min()), int(xs.max()), int(xs.size)))

    long_cols = []
    for x in range(width):
        ys = np.flatnonzero(black[:, x])
        if ys.size >= col_threshold:
            long_cols.append((x, int(ys.min()), int(ys.max()), int(ys.size)))

    if len(long_rows) < 2 or len(long_cols) < 2:
        bbox = bbox_from_mask(black)
        return {"detected": False, "bbox": bbox}

    top = min(y for y, _, _, _ in long_rows)
    bottom = max(y for y, _, _, _ in long_rows)
    left = min(x for x, _, _, _ in long_cols)
    right = max(x for x, _, _, _ in long_cols)

    top_rows = [y for y, x0, x1, _ in long_rows if abs(y - top) <= 2 and x0 <= left + 3 and x1 >= right - 3]
    bottom_rows = [y for y, x0, x1, _ in long_rows if abs(y - bottom) <= 2 and x0 <= left + 3 and x1 >= right - 3]
    left_cols = [x for x, y0, y1, _ in long_cols if abs(x - left) <= 2 and y0 <= top + 3 and y1 >= bottom - 3]
    right_cols = [x for x, y0, y1, _ in long_cols if abs(x - right) <= 2 and y0 <= top + 3 and y1 >= bottom - 3]

    line_widths = [len(top_rows), len(bottom_rows), len(left_cols), len(right_cols)]
    line_widths = [v for v in line_widths if v > 0]
    line_width_px = median_or_none(line_widths)

    return {
        "detected": True,
        "bbox": [left, top, right, bottom],
        "line_width_px": line_width_px,
        "layer_percent": {
            "left": round(left / width * 100, 2),
            "top": round(top / height * 100, 2),
            "width": round((right - left) / width * 100, 2),
            "height": round((bottom - top) / height * 100, 2),
        },
    }


def detect_ticks(black: np.ndarray, frame: dict[str, Any]) -> dict[str, Any]:
    if not frame.get("detected"):
        return {}
    left, top, right, bottom = frame["bbox"]
    out: dict[str, Any] = {}

    bottom_band = black[bottom : min(black.shape[0], bottom + 14), left : right + 1]
    tick_cols = []
    for local_x in range(bottom_band.shape[1]):
        col = bottom_band[:, local_x]
        runs = runs_from_bool(col)
        if any(3 <= length <= 12 for _, _, length in runs):
            tick_cols.append(left + local_x)
    grouped = []
    for run in runs_from_bool(np.isin(np.arange(black.shape[1]), tick_cols)):
        grouped.append(round((run[0] + run[1]) / 2, 1))
    if grouped:
        out["x_tick_pixel_centers"] = grouped
        out["x_tick_spacing_px_median"] = median_or_none([int(round(grouped[i + 1] - grouped[i])) for i in range(len(grouped) - 1)])

    left_band = black[top : bottom + 1, max(0, left - 14) : left + 1]
    tick_rows = []
    for local_y in range(left_band.shape[0]):
        row = left_band[local_y, :]
        runs = runs_from_bool(row)
        if any(3 <= length <= 12 for _, _, length in runs):
            tick_rows.append(top + local_y)
    grouped_y = []
    if tick_rows:
        mask = np.isin(np.arange(black.shape[0]), tick_rows)
        for run in runs_from_bool(mask):
            grouped_y.append(round((run[0] + run[1]) / 2, 1))
    if grouped_y:
        out["y_tick_pixel_centers"] = grouped_y
    return out


def kmeans_rgb(points: np.ndarray, k: int, iterations: int = 20) -> tuple[np.ndarray, np.ndarray]:
    if len(points) <= k:
        centers = points.astype(float)
        labels = np.arange(len(points))
        return centers, labels

    unique = np.unique(points, axis=0)
    if len(unique) <= k:
        centers = unique.astype(float)
    else:
        # Deterministic farthest-point initialization.
        mean = unique.mean(axis=0)
        first = int(np.argmax(np.linalg.norm(unique - mean, axis=1)))
        centers = [unique[first].astype(float)]
        while len(centers) < k:
            dists = np.min([np.linalg.norm(unique - c, axis=1) for c in centers], axis=0)
            centers.append(unique[int(np.argmax(dists))].astype(float))
        centers = np.array(centers)

    labels = np.zeros(len(points), dtype=int)
    for _ in range(iterations):
        d = np.linalg.norm(points[:, None, :] - centers[None, :, :], axis=2)
        labels = np.argmin(d, axis=1)
        new_centers = centers.copy()
        for i in range(len(centers)):
            members = points[labels == i]
            if len(members):
                new_centers[i] = members.mean(axis=0)
        if np.allclose(new_centers, centers):
            break
        centers = new_centers
    return centers, labels


def detect_palette(arr: np.ndarray, black: np.ndarray, white: np.ndarray, frame: dict[str, Any]) -> list[dict[str, Any]]:
    h, w = arr.shape[:2]
    mask = ~black & ~white
    # Prefer pixels inside the frame; fall back to the whole image.
    if frame.get("detected"):
        left, top, right, bottom = frame["bbox"]
        inside = np.zeros(mask.shape, dtype=bool)
        inside[top : bottom + 1, left : right + 1] = True
        if int((mask & inside).sum()) > 50:
            mask &= inside

    pixels = arr[mask]
    if len(pixels) == 0:
        return []

    # Keep saturated colored curves and neutral gray curves, excluding pale antialiasing halos.
    mx = pixels.max(axis=1)
    mn = pixels.min(axis=1)
    sat = mx - mn
    keep = ((sat > 35) & (mx < 250)) | ((sat <= 18) & (mn > 55) & (mx < 210))
    pixels = pixels[keep]
    if len(pixels) == 0:
        return []

    exact = Counter(map(tuple, pixels.tolist()))
    exact_refined = []
    min_exact_count = max(25, int(len(pixels) * 0.015))
    for rgb, count in exact.most_common(120):
        if count < min_exact_count:
            continue
        mx = max(rgb)
        mn = min(rgb)
        sat = mx - mn
        is_curve_color = (sat > 30 and mn > 25 and mx < 245) or (sat <= 18 and 70 <= mn <= 210)
        if not is_curve_color:
            continue
        if any(np.linalg.norm(np.array(rgb) - np.array(e["rgb"])) < 24 for e in exact_refined):
            continue
        exact_refined.append({"rgb": list(map(int, rgb)), "hex": rgb_to_hex(tuple(map(int, rgb))), "sample_count": int(count)})
        if len(exact_refined) >= 8:
            break
    if len(exact_refined) >= 3:
        return exact_refined[:8]

    sample = pixels
    if len(sample) > 12000:
        step = max(1, len(sample) // 12000)
        sample = sample[::step]

    k = min(8, max(1, len(np.unique(sample, axis=0))))
    centers, labels = kmeans_rgb(sample.astype(float), k)
    entries = []
    for i, center in enumerate(centers):
        count = int((labels == i).sum())
        if count < max(20, len(sample) * 0.01):
            continue
        rgb = tuple(int(round(v)) for v in center)
        if max(rgb) > 245 and min(rgb) > 220:
            continue
        entries.append({"rgb": rgb, "hex": rgb_to_hex(rgb), "sample_count": count})

    # Merge near-duplicates by rounding to the nearest visually dominant exact color.
    refined = []
    for entry in exact_refined + sorted(entries, key=lambda x: x["sample_count"], reverse=True):
        center = np.array(entry["rgb"])
        candidates = [(rgb, count) for rgb, count in exact.most_common(200) if np.linalg.norm(np.array(rgb) - center) < 45]
        if candidates:
            rgb = candidates[0][0]
        else:
            rgb = entry["rgb"]
        if any(np.linalg.norm(np.array(rgb) - np.array(e["rgb"])) < 28 for e in refined):
            continue
        refined.append({"rgb": list(map(int, rgb)), "hex": rgb_to_hex(tuple(map(int, rgb))), "sample_count": entry["sample_count"]})
    return refined[:8]


def estimate_line_widths(arr: np.ndarray, palette: list[dict[str, Any]], frame: dict[str, Any]) -> list[dict[str, Any]]:
    if not palette:
        return []
    h, w = arr.shape[:2]
    inside = np.ones((h, w), dtype=bool)
    if frame.get("detected"):
        left, top, right, bottom = frame["bbox"]
        inside[:] = False
        inside[top : bottom + 1, left : right + 1] = True

    results = []
    arrf = arr.astype(float)
    for entry in palette:
        rgb = np.array(entry["rgb"], dtype=float)
        dist = np.linalg.norm(arrf - rgb, axis=2)
        mask = (dist < 55) & inside
        ys, xs = np.where(mask)
        if xs.size < 20:
            continue
        v_runs = []
        for x in range(int(xs.min()), int(xs.max()) + 1):
            for _, _, length in runs_from_bool(mask[:, x]):
                if 1 <= length <= 12:
                    v_runs.append(length)
        h_runs = []
        for y in range(int(ys.min()), int(ys.max()) + 1):
            for _, _, length in runs_from_bool(mask[y, :]):
                if 1 <= length <= 20:
                    h_runs.append(length)
        results.append(
            {
                "hex": entry["hex"],
                "rgb": entry["rgb"],
                "bbox": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                "pixel_count": int(xs.size),
                "stroke_width_px_estimate": median_or_none(v_runs + h_runs),
            }
        )
    return results


def detect_vertical_guides(black: np.ndarray, frame: dict[str, Any]) -> list[dict[str, Any]]:
    if not frame.get("detected"):
        return []
    left, top, right, bottom = frame["bbox"]
    guides = []
    for x in range(left + 3, right - 2):
        runs = [(a, b, n) for a, b, n in runs_from_bool(black[top : bottom + 1, x]) if 3 <= n <= 8]
        if len(runs) < 4:
            continue
        total = sum(n for _, _, n in runs)
        span = runs[-1][1] - runs[0][0] + 1
        if total >= 20 and span >= 35:
            guides.append(
                {
                    "x_px": x,
                    "x_layer_percent": round((x - left) / (right - left) * 100, 2),
                    "y0_px": top + runs[0][0],
                    "y1_px": top + runs[-1][1],
                    "dash_px_median": median_or_none([n for _, _, n in runs]),
                    "dash_count": len(runs),
                }
            )
    # Merge adjacent columns belonging to the same guide stroke.
    merged = []
    used = [False] * len(guides)
    for i, g in enumerate(guides):
        if used[i]:
            continue
        group = [g]
        used[i] = True
        for j in range(i + 1, len(guides)):
            if abs(guides[j]["x_px"] - group[-1]["x_px"]) <= 2:
                group.append(guides[j])
                used[j] = True
        merged.append(
            {
                "x_px": round(float(np.mean([v["x_px"] for v in group])), 1),
                "x_layer_percent": round(float(np.mean([v["x_layer_percent"] for v in group])), 2),
                "y0_px": min(v["y0_px"] for v in group),
                "y1_px": max(v["y1_px"] for v in group),
                "dash_px_median": median_or_none([int(round(v["dash_px_median"])) for v in group if v["dash_px_median"]]),
                "stroke_width_px_estimate": len(group),
            }
        )
    return merged


def analyze(image_path: Path) -> dict[str, Any]:
    image = Image.open(image_path).convert("RGB")
    arr = np.array(image)
    h, w = arr.shape[:2]
    maxc = arr.max(axis=2)
    minc = arr.min(axis=2)
    mean = arr.mean(axis=2)
    white = (minc > 248)
    black = (maxc < 50)
    dark = (maxc < 90)

    nonwhite_bbox = bbox_from_mask(~white)
    frame = detect_frame(black, w, h)
    palette = detect_palette(arr, black, white, frame)
    line_widths = estimate_line_widths(arr, palette, frame)
    guides = detect_vertical_guides(black, frame)
    ticks = detect_ticks(black, frame)

    exact_common = []
    for rgb, count in Counter(map(tuple, arr.reshape(-1, 3).tolist())).most_common(20):
        exact_common.append({"rgb": list(map(int, rgb)), "hex": rgb_to_hex(tuple(map(int, rgb))), "count": int(count)})

    return {
        "image": {"path": str(image_path), "width_px": w, "height_px": h},
        "nonwhite_bbox": nonwhite_bbox,
        "frame": frame,
        "ticks": ticks,
        "palette": palette,
        "line_width_estimates": line_widths,
        "vertical_guides": guides,
        "font_heuristics": {
            "likely_family": "Arial/Helvetica/DejaVu Sans for sans-serif scientific plots",
            "axis_title_pt": "estimate from label bbox, commonly 14-18 pt",
            "tick_label_pt": "commonly 9-12 pt",
            "annotation_pt": "commonly 8-11 pt",
        },
        "common_exact_colors": exact_common,
        "notes": [
            "Values are inferred from raster pixels and antialiasing.",
            "Verify text boxes and curve identity visually before finalizing template settings.",
        ],
    }


def markdown_report(data: dict[str, Any]) -> str:
    lines = []
    image = data["image"]
    lines.append("# Plot Bitmap Analysis")
    lines.append("")
    lines.append(f"- Image: `{image['path']}`")
    lines.append(f"- Size: `{image['width_px']} x {image['height_px']} px`")
    if data.get("nonwhite_bbox"):
        lines.append(f"- Non-white bbox: `{data['nonwhite_bbox']}`")
    frame = data.get("frame", {})
    lines.append("")
    lines.append("## Frame")
    if frame.get("detected"):
        lines.append(f"- Bbox `[left, top, right, bottom]`: `{frame['bbox']}`")
        lines.append(f"- Line width: `{frame.get('line_width_px')} px`")
        lines.append(f"- Layer percent: `{frame.get('layer_percent')}`")
    else:
        lines.append("- Frame not confidently detected.")
    lines.append("")
    lines.append("## Ticks")
    lines.append(f"```json\n{json.dumps(data.get('ticks', {}), indent=2)}\n```")
    lines.append("")
    lines.append("## Palette")
    for item in data.get("palette", []):
        lines.append(f"- `{item['hex']}` RGB{tuple(item['rgb'])}, sample count {item['sample_count']}")
    lines.append("")
    lines.append("## Line Width Estimates")
    for item in data.get("line_width_estimates", []):
        lines.append(
            f"- `{item['hex']}` bbox `{item['bbox']}`, stroke about `{item['stroke_width_px_estimate']} px`, pixels {item['pixel_count']}"
        )
    lines.append("")
    lines.append("## Vertical Guides")
    for item in data.get("vertical_guides", []):
        lines.append(
            f"- x `{item['x_px']} px` / `{item['x_layer_percent']}%` of layer, y `{item['y0_px']}-{item['y1_px']} px`, dash `{item['dash_px_median']} px`, width `{item['stroke_width_px_estimate']} px`"
        )
    lines.append("")
    lines.append("## Notes")
    for note in data.get("notes", []):
        lines.append(f"- {note}")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Estimate plot template parameters from a bitmap.")
    parser.add_argument("image", type=Path, help="Path to a raster plot image.")
    parser.add_argument("--json", dest="json_path", type=Path, help="Optional path for JSON output.")
    parser.add_argument("--markdown", dest="markdown_path", type=Path, help="Optional path for Markdown output.")
    args = parser.parse_args()

    data = analyze(args.image)
    text = markdown_report(data)
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    if args.markdown_path:
        args.markdown_path.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_path.write_text(text, encoding="utf-8")
    if not args.json_path and not args.markdown_path:
        print(text)


if __name__ == "__main__":
    main()
