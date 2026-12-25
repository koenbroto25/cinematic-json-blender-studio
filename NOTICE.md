# Third-party notices and distribution status

This file records third-party components used or expected by the development
environment. It is not a substitute for reviewing exact versions, licence
texts, notices, build flags, or patent obligations before distribution.

## Python runtime dependencies

- jsonschema 4.26.0 — MIT License; attribution belongs to its authors.
- Pillow 12.3.0 — HPND/Pillow licence; attribution belongs to its contributors.

Transitive dependencies must be captured from the actual build environment
before a binary release.

## External tools — operator-installed, not bundled

- Blender 5.2.5 LTS — GPL-2.0-or-later; Blender Foundation and contributors.
- Inkscape 1.4.4 — GPL-2.0-or-later; Inkscape contributors.
- FFmpeg 9.0.1 — licence depends on exact build configuration. Builds enabling
  GPL components (including common x264 builds) are GPL-affected. H.264 patent
  obligations are separate from copyright licensing.

These tools are invoked as separate local executables. This repository does
not bundle their binaries or claim that a particular external build is
approved for redistribution.

## Project licence

NOT SELECTED. No project-level open-source licence is granted by this notice.
Do not publish a release archive or represent the repository as licensed for
redistribution until the owner selects a project licence and completes the
dependency, attribution, and patent review.
