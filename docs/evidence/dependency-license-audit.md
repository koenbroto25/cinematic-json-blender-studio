# Dependency and License Audit — Cinematic JSON Blender Studio

**Repository:** koenbroto25/cinematic-json-blender-studio  
**Branch:** main  
**Audit date:** 2026-12-24  
**Machine:** Windows 11 Pro, Mybook Pro L3

## 1. Direct Dependencies (declared in repository)

| Package | Version | License | Source | Use in product | Distribution risk | Windows compatible | Attribution required |
|---------|---------|---------|--------|----------------|-------------------|--------------------|---------------------|
| jsonschema | 4.26.0 | MIT | PyPI | JSON Schema validation (tests) | Low | Yes | Yes |
| Pillow | 12.3.0 | HPND | PyPI | Image processing (tests) | Low | Yes | Yes |

## 2. Transitive Python Dependencies (via jsonschema)

| Package | Version | License | Source | Use | Distribution risk | Windows compatible | Attribution required |
|---------|---------|---------|--------|-----|-------------------|--------------------|---------------------|
| attrs | 26.1.0 | MIT | PyPI | jsonschema dependency | Low | Yes | Yes |
| jsonschema-specifications | 2025.9.1 | MIT | PyPI | jsonschema dependency | Low | Yes | Yes |
| referencing | 0.37.0 | MIT | PyPI | jsonschema dependency | Low | Yes | Yes |
| rpds-py | 2026.9.1 | MIT OR Apache-2.0 | PyPI | jsonschema dependency | Low | Yes | Yes |

## 3. External Tools (user-installed, NOT bundled)

| Tool | Version | License | Source | Use in product | Distribution risk | Windows compatible | Attribution required | Bundling approved |
|------|---------|---------|--------|----------------|-------------------|--------------------|---------------------|-------------------|
| Blender | 5.2.5 LTS | GPL-2.0-or-later | https://download.blender.org | 3D rendering (EEVEE/Cycles) | High (GPL) | Yes | Yes | No |
| Inkscape | 1.4.4 | GPL-2.0-or-later | https://media.inkscape.org | 2D SVG rendering | High (GPL) | Yes | Yes | No |
| FFmpeg | 9.0.1 (gyan.dev build) | LGPL v2.1+ (with GPL components) | https://www.gyan.dev/ffmpeg/ | Composition, encoding | High (GPL build: --enable-gpl, --enable-libx264) | Yes | Yes | No |

### FFmpeg license notes
- Build configuration includes `--enable-gpl` and `--enable-libx264`
- x264 is GPL-licensed, making this FFmpeg build effectively GPL for distribution purposes
- H.264 patent licensing is separate from FFmpeg copyright
- **Not approved for bundling** until distribution license decision is made
- MVP policy: rely on user-installed FFmpeg, do not bundle

## 4. System Runtime (not bundled)

| Tool | Version | License | Source | Use | Windows compatible |
|------|---------|---------|--------|-----|-------------------|
| Python | 3.15.2 | PSF-2.0 | https://python.org | Test runner, validation scripts | Yes |
| Node.js | v24.23.0 | MIT | https://nodejs.org | Future UI runtime target | Yes |
| npm | 11.19.1 | Artistic-2.0 | bundled with Node | Package management | Yes |
| Git | 2.52.0 | GPL-2.0 | https://git-scm.com | Version control | Yes |

## 5. License Risk Summary

| Risk | Level | Mitigation |
|------|-------|------------|
| GPL tools (Blender, Inkscape) distributed with product | High | Do not bundle; require user installation; keep orchestration separate |
| FFmpeg GPL build | High | Do not bundle; user installs system FFmpeg; audit before any distribution |
| H.264 patent | Medium | Not addressed by FFmpeg license; separate patent review needed for distribution |
| Python test deps (MIT/HPND) | Low | Standard attribution in NOTICE file |

## 6. Compatibility Status

| Component | Windows 11 compatible | Tested on this machine |
|-----------|----------------------|----------------------|
| Python 3.15.2 | Yes | Yes |
| Node.js v24.23.0 | Yes | Yes |
| Blender 5.2.5 LTS | Yes | Yes (EEVEE + Cycles render tested) |
| Inkscape 1.4.4 | Yes | Yes (SVG to RGBA PNG tested) |
| FFmpeg 9.0.1 | Yes | Yes (encode/probe tested) |
| jsonschema 4.26.0 | Yes | Yes |
| Pillow 12.3.0 | Yes | Yes |

## 7. Attribution Requirements

If the product is distributed, the following attributions are required:
- Blender: GPL-2.0-or-later, Stichting Blender Foundation
- Inkscape: GPL-2.0-or-later, Inkscape developers
- FFmpeg: LGPL v2.1+, FFmpeg developers
- jsonschema: MIT, Julian Berman
- Pillow: HPND, Eric S. Raymond et al.
- attrs: MIT, Hynek Schlawack
- referencing: MIT, Samuel Colvin
- rpds-py: MIT OR Apache-2.0

## 8. Decision

- **Adopt**: Blender 5.2.5 LTS, Inkscape 1.4.4, FFmpeg 9.0.1 (system-installed, not bundled)
- **Deferred bundling**: All GPL tools require separate distribution compliance review
- **No bundling**: MVP relies on user-installed Blender, Inkscape, FFmpeg
- **Python test deps**: Safe to include in development environment
