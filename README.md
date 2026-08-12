# Codex Research Skills

面向科研绘图还原与论文深度解读的 Codex Skills。

This repository contains reusable Codex skills for scientific figure
reconstruction and evidence-based academic paper analysis.

## Included Skills

| Skill | Purpose |
| --- | --- |
| [Reverse Plot Template](reverse-plot-template/) | Reverse-engineer scientific plots from images or PDFs and produce calibrated Python, Matplotlib, OriginPro, MATLAB, CSV, and PNG artifacts. |
| [Grandma100 Paper Analysis](grandma100-las-ultimate/) | Produce a rigorous but accessible paper analysis covering pages, figures, tables, equations, experiments, theory, evidence strength, and reviewer perspectives. |

## Installation

Clone the repository:

```bash
git clone https://github.com/GuoWeimse/codex-research-skills.git
```

### Windows PowerShell

```powershell
New-Item -ItemType Directory -Force "$HOME\.codex\skills" | Out-Null
Copy-Item -Recurse ".\codex-research-skills\reverse-plot-template" "$HOME\.codex\skills\"
Copy-Item -Recurse ".\codex-research-skills\grandma100-las-ultimate" "$HOME\.codex\skills\"
```

### macOS or Linux

```bash
mkdir -p ~/.codex/skills
cp -R codex-research-skills/reverse-plot-template ~/.codex/skills/
cp -R codex-research-skills/grandma100-las-ultimate ~/.codex/skills/
```

Restart Codex after installation so it can discover the new skills.

## Reverse Plot Template

Use this skill when you have a bitmap, screenshot, exported figure, or PDF and
need an editable reconstruction.

Example prompts:

```text
Use $reverse-plot-template to reconstruct this figure from the attached image.
Generate a pixel-calibrated Python plot, digitized CSV files, and an editable
OriginPro project.
```

```text
Use $reverse-plot-template to reconstruct Figure 1 from this PDF. Match the
page size, DPI, fonts, strokes, colors, axes, error bars, and panel geometry.
Also provide MATLAB plotting parameters.
```

Typical outputs:

- Runnable Python reconstruction script
- Matplotlib PNG at the declared dimensions and DPI
- Digitized CSV data
- Editable OriginPro `.opju` and Origin-exported PNG when automation is available
- Origin, Matplotlib, and MATLAB parameter tables
- Pixel-difference diagnostics and calibration notes

Minimum bitmap-analyzer dependencies:

```bash
python -m pip install numpy pillow
```

Full reconstruction may also use Matplotlib, SciPy, PyMuPDF, OriginPro, or
MATLAB depending on the requested outputs and the local environment.
Reconstructed data remain estimates unless the original source data are
available.

## Grandma100 Paper Analysis

Use this skill for complete, evidence-traceable analysis of a paper, preprint,
thesis, or supporting information.

Example prompt:

```text
Use $grandma100-las-ultimate to analyze the attached paper. Explain every
figure, table, equation, experiment, and theoretical result in Chinese, while
preserving the evidence boundaries and reviewer-level criticism.
```

Typical outputs:

- One complete Markdown report per paper
- Page or section coverage map
- Embedded figure assets extracted from the source PDF
- Equation, experiment, and theory explanations
- Claim-evidence table and alternative interpretations
- Reviewer and PI perspectives
- Terminology, FAQ, memory cards, and coverage audit

The full three-library archival workflow additionally expects the companion
Codex, Obsidian, and Zotero skills and integrations named in
[`grandma100-las-ultimate/SKILL.md`](grandma100-las-ultimate/SKILL.md).

## References

Facts-only reference notes that support the skills but are not skill workflows
themselves.

| Document | Purpose |
| --- | --- |
| [Veusz Version Reference](references/veusz.md) | Current Veusz release, license, Python/Qt dependency matrix, and install methods. |

## Repository Structure

```text
codex-research-skills/
|-- README.md
|-- references/
|   `-- veusz.md
|-- reverse-plot-template/
|   |-- SKILL.md
|   |-- agents/
|   |   `-- openai.yaml
|   `-- scripts/
|       `-- analyze_plot_bitmap.py
`-- grandma100-las-ultimate/
    `-- SKILL.md
```

## Updating

Pull the latest changes, then copy the desired skill directories into
`~/.codex/skills/` again:

```bash
git pull
```

Each skill's `SKILL.md` is the authoritative workflow specification.
