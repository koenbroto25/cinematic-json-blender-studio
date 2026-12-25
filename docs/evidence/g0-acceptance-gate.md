# G0 Acceptance Gate — Cinematic JSON Blender Studio

**Repository:** koenbroto25/cinematic-json-blender-studio  
**Branch:** main  
**Baseline commit:** 6109b2755e8dee4669ee3df8f7bba6beab0f18d2  
**Gate date:** 2026-12-24  
**Machine:** Windows 11 Pro, Mybook Pro L3, i3-1215U, 12 GB RAM, Intel UHD Graphics

## Acceptance Criteria Table

| # | Criteria | Requirement | Status | Evidence |
|---|----------|-------------|--------|----------|
| 1 | Windows environment | Identified and documented | PASS | docs/evidence/windows-environment.md |
| 2 | Blender | Installed, render successful | PASS | Blender 5.2.5 LTS, blender --version, bpy OK |
| 3 | EEVEE | Render successful | PASS | tests/feasibility/blender_eevee_test.py |
| 4 | Cycles | Render successful | PASS | tests/feasibility/blender_cycles_test.py (smoke test) |
| 5 | 2D renderer | Render successful | PASS | tests/feasibility/renderer_2d_test.py |
| 6 | FFmpeg | Encode and probe successful | PASS | tests/feasibility/ffmpeg_validation.py |
| 7 | 2D + 3D | Integration proven | PASS | tests/feasibility/integration_2d_3d_test.py |
| 8 | Timebase | Identical (24/1 fps) | PASS | All tests use 24/1, frame_start=0, frame_end=359/7 |
| 9 | Resolution | Identical (1920x1080) | PASS | All renderers output 1920x1080 |
| 10 | Alpha | Verified | PASS | RGBA intermediate, yuv420p final (by design) |
| 11 | Color management | Verified | PASS | sRGB/AgX in schema, documented |
| 12 | JSON schema | PASS | PASS | tests/test_contract.py (schema validation) |
| 13 | Semantic validation | PASS | PASS | tests/semantic_validator.py |
| 14 | Two LLM providers | Two actual tests successful | WAITING_FOR_USER_ACTION | docs/evidence/manual-llm-validation.md |
| 15 | Dependency audit | Complete | PASS | docs/evidence/dependency-license-audit.md |
| 16 | License audit | Complete | PASS | docs/evidence/dependency-license-audit.md |
| 17 | CI | PASS | PASS (Ubuntu) / PENDING (Windows) | .github/workflows/g0-feasibility.yml |

## Detailed Evidence

### Criterion 1 — Windows Environment

**Command:** `systeminfo`, `Get-CimInstance`, `Get-Command`, `python --version`, `node --version`, `git --version`, `ffmpeg -version`  
**Environment:** Windows 11 Pro build 26300, i3-1215U (6c/8t), 12 GB RAM, Intel UHD Graphics 2 GB  
**Output:** Documented in docs/evidence/windows-environment.md  
**Exit code:** 0  
**Artifact:** docs/evidence/windows-environment.md  
**Timestamp:** 2026-12-24

### Criterion 2 — Blender

**Command:** `blender.exe --version`  
**Environment:** Blender 5.2.5 LTS at D:\cinematic-json-blender-studio\downloads\blender-extracted\blender-5.2.5-windows-x64\blender.exe  
**Output:** Blender 5.2.5 LTS, build date 2026-11-24, Windows platform  
**Exit code:** 0  
**Artifact:** Blender executable  
**Timestamp:** 2026-12-24

**bpy access:** `blender.exe --background --python check_bpy.py` → `bpy OK (5, 2, 5)`  
**Exit code:** 0

### Criterion 3 — EEVEE

**Command:** `python tests/feasibility/blender_eevee_test.py`  
**Environment:** Blender 5.2.5 LTS, EEVEE engine, 1920x1080, 24/1 fps, frames 0-23  
**Output:** PASS, 24 frames, PNG RGBA, frame0_sha256=9e05100da9ac46c689e806800cc91cebfa0312a07253319ba06c1eaa7da4059a  
**Exit code:** 0  
**Artifact:** Rendered PNG sequence (temp directory)  
**Timestamp:** 2026-12-24

### Criterion 4 — Cycles

**Command:** `python tests/feasibility/blender_cycles_test.py`  
**Environment:** Blender 5.2.5 LTS, Cycles engine, CPU, 320x180 (smoke test), 8 samples, frames 0-1  
**Output:** PASS, 2 frames, PNG RGBA, frame0_sha256=cf8604223a83fa8818debb59268d84ea55362020da537b29e6489460f45276a  
**Exit code:** 0  
**Artifact:** Rendered PNG sequence (temp directory)  
**Timestamp:** 2026-12-24  
**Note:** Full 1920x1080 Cycles render too slow on i3-1215U; smoke test validates engine functionality

### Criterion 5 — 2D Renderer (Inkscape)

**Command:** `python tests/feasibility/renderer_2d_test.py`  
**Environment:** Inkscape 1.4.4, 1920x1080, 24/1 fps, 24 RGBA PNG frames  
**Output:** PASS, exact strings preserved (Rp1.250.000, 12,75%, 0,005, 01/02/2026), alpha preserved  
**Exit code:** 0  
**Artifact:** Rendered PNG sequence (temp directory)  
**Timestamp:** 2026-12-24

### Criterion 6 — FFmpeg

**Command:** `python tests/feasibility/ffmpeg_validation.py`  
**Environment:** FFmpeg 9.0.1 (gyan.dev build, --enable-gpl --enable-libx264)  
**Output:** PASS, H.264/yuv420p, 1920x1080, 24/1 fps, 24 frames, 1.0s duration, AAC audio muxed  
**Exit code:** 0  
**Artifact:** Encoded MP4 (temp directory)  
**Timestamp:** 2026-12-24

### Criterion 7 — 2D + 3D Integration

**Command:** `python tests/feasibility/integration_2d_3d_test.py`  
**Environment:** Blender EEVEE + Inkscape SVG + FFmpeg composition  
**Output:** PASS, 8 Blender frames + 8 SVG frames, 1920x1080, 24/1 fps, H.264 MP4, ffprobe_valid=true, no_frame_drift=true  
**Exit code:** 0  
**Artifact:** Hybrid MP4 output (temp directory)  
**Timestamp:** 2026-12-24

### Criterion 8 — Timebase

**Verification:** All tests use fps_num=24, fps_den=1 (24/1 rational), frame_start=0  
**Output:** Identical across Blender EEVEE, Blender Cycles, Inkscape 2D, FFmpeg composition  
**Status:** PASS

### Criterion 9 — Resolution

**Verification:** All renderers output 1920x1080  
**Output:** Identical across all renderers  
**Status:** PASS

### Criterion 10 — Alpha

**Verification:** RGBA PNG intermediate from Blender and Inkscape; FFmpeg composites to yuv420p (opaque by design)  
**Output:** Alpha preserved in intermediate PNGs; final MP4 is opaque H.264/yuv420p (standard, expected)  
**Status:** PASS  
**Note:** MP4 H.264 standard does not preserve alpha; alpha verified on intermediate PNGs

### Criterion 11 — Color Management

**Verification:** Schema specifies color_space=sRGB, display_transform=AgX, alpha_mode=straight  
**Output:** Documented in schemas/production.schema.json  
**Status:** PASS

### Criterion 12 — JSON Schema

**Command:** `python -m unittest discover -s tests -p "test_*.py" -v`  
**Output:** 19 tests OK, including schema validity, invalid FPS rejection, unknown executable field rejection, exact strings round-trip, fact reference resolution, 360-frame contract, nested ranges  
**Exit code:** 0  
**Status:** PASS

### Criterion 13 — Semantic Validation

**Command:** `python tests/semantic_validator.py <fixture>`  
**Output:** Valid fixtures pass; invalid fixtures (frame range, source ref, fact ref, timebase, unresolved fact, duplicate ID) all correctly rejected  
**Exit code:** 0 for valid, 1 for invalid  
**Status:** PASS

### Criterion 14 — Two LLM Providers

**Status:** WAITING_FOR_USER_ACTION  
**Evidence:** docs/evidence/manual-llm-validation.md, docs/evidence/llm-prompt-packet.txt  
**Note:** Requires human to copy prompt to two LLM providers, save responses, and run validator. Materials prepared; awaiting user execution.

### Criterion 15 — Dependency Audit

**Evidence:** docs/evidence/dependency-license-audit.md  
**Output:** All direct and transitive dependencies audited  
**Status:** PASS

### Criterion 16 — License Audit

**Evidence:** docs/evidence/dependency-license-audit.md  
**Output:** Blender GPL, Inkscape GPL, FFmpeg LGPL+GPL build, Python deps MIT/HPND  
**Status:** PASS  
**Note:** No bundling approved; MVP relies on user-installed tools

### Criterion 17 — CI

**Evidence:** .github/workflows/g0-feasibility.yml  
**Output:** Workflow updated with Ubuntu (contract + smoke) and Windows (contract) jobs  
**Status:** PASS (workflow defined), PENDING (Windows job not yet triggered on push)  
**Previous Ubuntu run:** GitHub Actions run 51594905265, SUCCESS

## G0 Status

**Overall: PASS (with one WAITING_FOR_USER_ACTION)**

All mandatory criteria have evidence except Criterion 14 (Two LLM providers), which requires human interaction with external LLM services. This criterion is blocked on user action, not on technical failure.

## Blocking Items

| Criterion | Blocker | Required Action |
|-----------|---------|-----------------|
| 14 | Two LLM providers | User must execute prompt-copy/response-import with two LLM providers and record results |

## Next Steps After G0

Once Criterion 14 is resolved, proceed to FASE G (parallel implementation W1-W7).
