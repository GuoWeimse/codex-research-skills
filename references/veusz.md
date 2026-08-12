# Veusz Version Reference

Veusz 开源版本与运行环境的事实速查表。

This is a facts-only reference for the Veusz scientific plotting package: current
release, supported dependency versions, and install methods. It is not a skill
workflow, and Veusz is not currently one of the output targets of
[Reverse Plot Template](../reverse-plot-template/).

Last verified: **2026-08-12**.

## Current Release

| Field | Value |
| --- | --- |
| Latest version | **4.2.1** |
| Release date | 2026-04-04 |
| License | GNU General Public License v2 or later (GPLv2+) |
| Upstream repository | https://github.com/veusz/veusz |
| Homepage | https://veusz.github.io/ |
| PyPI | https://pypi.org/project/veusz/ |
| conda-forge | https://anaconda.org/conda-forge/veusz (also 4.2.1) |

## Release Timeline

| Version | Date |
| --- | --- |
| 4.2.1 | 2026-04-04 (current) |
| 4.2 | 2025-10-11 |
| 4.1 | 2025-06-13 |
| 4.0 | 2025-06-01 |
| 3.6.2 | 2023-02-26 (last 3.x release) |

The 4.x series is the current major line. The 3.x line ended at 3.6.2 and
predates the move to Qt6.

## 4.2.1 Changelog

A maintenance release on top of 4.2.

Features:

- Change tutorial highlight color to magenta.

Fixes:

- Fix missing icon in tutorial.
- Move data settings to top in fit widget.
- Fix silent uninstallation.
- Fix wrong size output PDF on macOS.

Build:

- Update to qt-6.10.2 in binary builds.

## Required Dependencies

Source: upstream [`INSTALL.md`](https://github.com/veusz/veusz/blob/master/INSTALL.md).

| Dependency | Minimum | Notes |
| --- | --- | --- |
| Python | 3.8 | PyPI classifiers cover 3.8 through 3.13 |
| Qt | 6.3 | The 4.x series requires Qt6 |
| PyQt | 6.3 | PyQt6 |
| SIP | 6.5 | |
| NumPy | 1.10 | |

## Optional Dependencies

| Package | Minimum | Enables |
| --- | --- | --- |
| `h5py` | — | HDF5 file support |
| `astropy` | — | FITS file support |
| `pyemf3` | 3.3 | EMF output |
| `iminuit` | 2 | Better fitting |
| Ghostscript | — | EPS/PS output |
| `dbus-python` | — | D-BUS support |
| Sphinx | — | Rebuilding the documentation |

## Installation

From PyPI:

```bash
python -m pip install veusz
```

PyPI ships **source distributions only** — 4.2.1 has no binary wheels for any
platform. A `pip install` therefore compiles the C++ extensions locally and
needs a full Qt6 + SIP + PyQt6 build environment. On Windows and macOS, prefer
the official binaries or conda-forge instead.

From conda-forge:

```bash
conda install -c conda-forge veusz
```

conda-forge currently ships 4.2.1, but note that conda is a community packaging
route and is not listed on the official download page.

Official binaries (https://veusz.github.io/download/):

- Windows: installer and portable ZIP, 64-bit, Windows 10 or later.
- macOS: DMG for arm64 and for x86_64. Gatekeeper must be worked around on
  first launch.
- Linux: 64-bit x86-64 binary package as `tar.xz`.
- Source: compressed tarball with installation notes.

All official downloads are published with GPG signatures.

Distribution packages exist for Debian, Fedora, Flatpak, FreeBSD, Gentoo,
NetBSD, Nixpkgs, OpenBSD, openSUSE, and an Ubuntu PPA.

## Building From Source

- A working Qt6 development installation is required.
- On Ubuntu/Debian, using the system Python requires Ubuntu 24.04 or later.

## Sources

- https://veusz.github.io/news/
- https://veusz.github.io/news/2026/04/04/veusz-4.2.1
- https://github.com/veusz/veusz/releases
- https://pypi.org/project/veusz/
- https://anaconda.org/conda-forge/veusz
- https://raw.githubusercontent.com/veusz/veusz/master/INSTALL.md
- https://veusz.github.io/download/

Re-check these sources before relying on the version numbers above; the
`Last verified` date at the top of this file indicates how stale they may be.
