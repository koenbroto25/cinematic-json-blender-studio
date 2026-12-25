# Windows Environment Audit — Cinematic JSON Blender Studio

**Repository:** koenbroto25/cinematic-json-blender-studio  
**Branch:** main  
**Baseline commit:** 6109b2755e8dee4669ee3df8f7bba6beab0f18d2  
**Audit date:** 2026-12-24  
**Machine:** Mybook Pro L3

## 1. Operating System

| Item | Value |
|------|-------|
| OS Name | Microsoft Windows 11 Pro |
| OS Version | 10.0.26300 |
| Build | 26300 |
| Manufacturer | Microsoft Corporation |
| System Model | Mybook Pro L3 |
| System Type | x64-based PC |
| Total Physical Memory | 12,884,901,888 bytes (~12 GB) |

## 2. CPU

| Item | Value |
|------|-------|
| Name | 12th Gen Intel(R) Core(TM) i3-1215U |
| Cores | 6 |
| Logical Processors | 8 |

## 3. GPU

| Item | Value |
|------|-------|
| Name | Intel(R) UHD Graphics |
| Adapter RAM | 2,147,479,552 bytes (~2 GB shared) |
| Driver Version | 32.0.101.7080 |

## 4. Toolchain

| Tool | Version | Path | Status |
|------|---------|------|--------|
| Python | 3.15.2 | C:\Python315\python.exe | Installed |
| Node.js | v24.23.0 | C:\Program Files\nodejs\node.exe | Installed |
| npm | 11.19.1 | C:\Program Files\nodejs | Installed |
| Git | 2.52.0.windows.1 | C:\Program Files\Git\cmd\git.exe | Installed |
| FFmpeg | 9.0.1-full_build-www.gyan.dev | C:\Users\MyBook Pro L\AppData\Local\Mi... | Installed |
| ffprobe | 9.0.1-full_build-www.gyan.dev | C:\Users\MyBook Pro L\AppData\Local\Mi... | Installed |
| Inkscape | NOT FOUND | — | Not installed |
| Blender | NOT FOUND | — | Not installed |

## 5. FFmpeg build details

ffmpeg version 9.0.1-full_build-www.gyan.dev  
Copyright (c) 2000-2026 the FFmpeg developers  
built with gcc 16.1.0 (Rev2, Built by MSYS2 project)

**Configuration includes:** `--enable-gpl --enable-libx264 --enable-libx265 --enable-libvpx --enable-libmp3lame --enable-libopus --enable-libvorbis --enable-libass --enable-libfreetype --enable-frei0r --enable-libaom --enable-libdav1d --enable-libsvtav1 --enable-libwebp --enable-libjxl --enable-openssl --enable-gnutls --enable-mediafoundation --enable-amf --enable-dxva2 --enable-d3d11va --enable-d3d12va`

**GPL-enabled:** Yes (`--enable-gpl`, `--enable-libx264`). This build is **not approved for bundling** until a distribution license decision is made. H.264 patent review is separate from FFmpeg's copyright license.

## 6. Not yet installed (pending FASE B2/B4)

- Blender 5.2.5 LTS — required for EEVEE and Cycles rendering. Not installed. Will be installed from official Blender source.
- Inkscape 1.4+ — required for SVG 2D renderer fallback. Not installed. Will be installed from official Inkscape source.

## 7. Notes

- wmic is deprecated on this Windows 11 build; CIM cmdlets used instead.
- FFmpeg is present via a user-local install (AppData\Local\Microsoft\WindowsApps likely winget/MS Store).
- Python 3.15.2 is newer than the runner's Python 3.13.5 target; Blender 5.2 bundles its own Python 3.13.
- Node.js v24.23.0 is newer than the Node 26 LTS target documented in the roadmap; target pin pending app scaffold.
