# Test Evidence — Cinematic JSON Blender Studio

**Repository:** koenbroto25/cinematic-json-blender-studio  
**Report date:** 2026-12-25 (historical evidence reconciled)  
**Machine:** Windows 11 Pro build 26300, i3-1215U (6c/8t), 12 GB RAM, Intel UHD Graphics 2 GB

## Current CI evidence — 2026-12-25

Run 51731527614 on code SHA ae54ccd792c755a515f8bd508f4d5e14c0a784d5 completed SUCCESS (3/3): 142 selected tests in each Linux/Windows contract job and SVG/FFmpeg smoke. The current workflow does not invoke tests/e2e/test_e2e.py or Blender rendering. All test counts below are historical workstation evidence from 2026-12-24, not a current-HEAD rerun.

## Test Summary

| Suite | Tests | Passed | Failed | Status |
|-------|-------|--------|--------|--------|
| Contract + Semantic (unit) | 35 | 35 | 0 | PASS |
| Style profiles (P4) | 19 | 19 | 0 | PASS |
| End-to-end (P5) | 9 | 9 | 0 | PASS |
| **Total unit tests** | **63** | **63** | **0** | **PASS** |
| Feasibility/Integration | 5 | 5 | 0 | PASS |
| **Grand total** | **68** | **68** | **0** | **PASS** |

## Unit Test Details

### Contract Tests (tests/test_contract.py) — 35 tests

All 35 tests pass, covering:

| Test | Description | Status |
|------|-------------|--------|
| test_fixture_is_valid | Valid production JSON passes schema | PASS |
| test_invalid_fps_is_rejected | fps_den=0 rejected by schema | PASS |
| test_unknown_executable_field_is_rejected | execute_python rejected by schema | PASS |
| test_exact_strings_round_trip | Factual strings preserved exactly | PASS |
| test_fact_references_resolve | All fact_ids reference valid facts | PASS |
| test_frame_contract_is_360_frames_at_24fps | 360 frames at 24/1 fps | PASS |
| test_scene_and_shot_ranges_are_nested | Shot ranges within scene ranges | PASS |
| test_valid_minimal_passes_semantic | Minimal fixture passes semantic validation | PASS |
| test_valid_complex_passes_semantic | Complex fixture passes semantic validation | PASS |
| test_valid_passes_semantic | Standard fixture passes semantic validation | PASS |
| test_invalid_frame_range_rejected | frame_start > frame_end rejected | PASS |
| test_invalid_source_ref_rejected | Unknown source_id rejected | PASS |
| test_invalid_fact_ref_rejected | Unknown fact_id rejected | PASS |
| test_invalid_executable_rejected_by_schema | Executable field rejected | PASS |
| test_invalid_timebase_rejected | fps_den=0 rejected semantically | PASS |
| test_invalid_unresolved_fact_rejected | Unresolved fact with approval rejected | PASS |
| test_invalid_duplicate_id_rejected | Duplicate fact IDs rejected | PASS |
| test_duplicate_scene_id_rejected | Duplicate scene IDs rejected | PASS |
| test_shot_outside_scene_rejected | Shot outside scene range rejected | PASS |
| test_provider1_response_is_valid | Provider 1 LLM response SEMANTIC VALID | PASS |
| test_provider2_response_is_invalid | Provider 2 LLM response SEMANTIC INVALID | PASS |
| test_scene_missing_frame_start | Missing scene frame_start rejected | PASS |
| test_scene_missing_frame_end | Missing scene frame_end rejected | PASS |
| test_shot_missing_frame_start | Missing shot frame_start rejected | PASS |
| test_shot_missing_frame_end | Missing shot frame_end rejected | PASS |
| test_output_missing_frame_start | Missing output frame_start rejected | PASS |
| test_output_missing_frame_end | Missing output frame_end rejected | PASS |
| test_frame_range_as_string | String frame range rejected | PASS |
| test_output_valid_frame_range_passes | Valid output frame range passes | PASS |
| test_malformed_json_handled | Malformed JSON handled gracefully | PASS |
| test_file_not_found_handled | Missing file handled gracefully | PASS |
| test_unknown_references_still_detected | Existing rule: unknown refs detected | PASS |
| test_unresolved_fact_blocks_approval | Existing rule: unresolved facts block | PASS |
| test_invalid_timebase_still_detected | Existing rule: invalid timebase detected | PASS |

### Style Profile Tests (tests/style/test_profiles.py) — 19 tests

| Test | Description | Status |
|------|-------------|--------|
| test_all_eight_profiles_exist | All 8 profiles defined | PASS |
| test_list_profiles_returns_eight | list_profiles() returns 8 | PASS |
| test_priority_profiles_are_education_profiles | 2 priority education profiles | PASS |
| test_get_profile_returns_correct_instance | get_profile() works | PASS |
| test_get_profile_raises_for_unknown_id | Unknown ID raises KeyError | PASS |
| test_profile_to_dict_has_all_fields | All fields present in dict | PASS |
| test_all_profiles_pass_validation | All profiles valid | PASS |
| test_each_profile_is_valid | is_profile_valid() returns True | PASS |
| test_validate_profile_returns_errors_for_invalid | Invalid profile returns errors | PASS |
| test_build_render_context | Render context from profile | PASS |
| test_blender_job_from_context | BlenderJob from context | PASS |
| test_visual_layers_for_3d_profile | 3D profile → ["blender_3d"] | PASS |
| test_visual_layers_for_2d_profile | 2D profile → ["svg_2d"] | PASS |
| test_visual_layers_for_hybrid_profile | Hybrid → ["blender_3d", "svg_2d"] | PASS |
| test_get_profile_integration | Integration info | PASS |
| test_list_all_profile_configs | 8 configs listed | PASS |
| test_all_profile_fixtures_exist | All fixture JSONs exist | PASS |
| test_all_profile_fixtures_are_valid_json | All fixtures valid JSON | PASS |
| test_all_profiles_combined_fixture | Combined fixture valid | PASS |

### E2E Tests (tests/e2e/test_e2e.py) — 9 tests

| Test | Description | Status |
|------|-------------|--------|
| test_project_creation_and_source_import | P1 project + source import + SHA256 | PASS |
| test_path_traversal_protection | W7 path traversal blocked | PASS |
| test_prompt_composition_and_validation | W2 prompt + validation | PASS |
| test_blender_eeeve_render_e2e | W3 Blender EEVEE render | PASS |
| test_svg_render_e2e | W4 SVG render with exact strings | PASS |
| test_ffmpeg_composition_e2e | W6 FFmpeg encode + validate | PASS |
| test_style_profile_integration_e2e | P4 profile → pipeline integration | PASS |
| test_security_e2e | W7 security validation | PASS |
| test_full_pipeline_frame_consistency | P5 frame/FPS/resolution consistency | PASS |

## Feasibility/Integration Tests

### FFmpeg Validation (tests/feasibility/ffmpeg_validation.py)

| Check | Value | Status |
|-------|-------|--------|
| PNG frames | 24 | PASS |
| Resolution | 1920×1080 | PASS |
| FPS | 24/1 | PASS |
| Codec | h264 | PASS |
| Pixel format | yuv420p | PASS |
| Duration | 1.0s | PASS |
| Audio muxed | AAC | PASS |
| ffprobe valid | true | PASS |

### 2D Renderer (tests/feasibility/renderer_2d_test.py)

| Check | Value | Status |
|-------|-------|--------|
| Renderer | Inkscape CLI 1.4.4 | PASS |
| Resolution | 1920×1080 | PASS |
| Frame count | 24 | PASS |
| Format | PNG RGBA | PASS |
| Alpha preserved | true | PASS |
| Exact strings | Rp1.250.000, 12,75%, 0,005, 01/02/2026 | PASS |

### Blender EEVEE (tests/feasibility/blender_eevee_test.py)

| Check | Value | Status |
|-------|-------|--------|
| Blender version | 5.2.5 LTS | PASS |
| Engine | EEVEE | PASS |
| Resolution | 1920×1080 | PASS |
| Frame count | 24 | PASS |
| Format | PNG RGBA | PASS |
| bpy accessible | true | PASS |

### Blender Cycles (tests/feasibility/blender_cycles_test.py)

| Check | Value | Status |
|-------|-------|--------|
| Engine | CYCLES | PASS |
| Device | CPU | PASS |
| Resolution | 320×180 (smoke) | PASS |
| Samples | 8 | PASS |
| Frame count | 2 | PASS |
| Format | PNG RGBA | PASS |

### 2D+3D Integration (tests/feasibility/integration_2d_3d_test.py)

| Check | Value | Status |
|-------|-------|--------|
| Blender frames | 8 | PASS |
| SVG frames | 8 | PASS |
| Resolution | 1920×1080 | PASS |
| FPS | 24/1 | PASS |
| Timebase identical | true | PASS |
| No frame drift | true | PASS |
| ffprobe valid | true | PASS |
| Factual text preserved | Rp1.250.000 | PASS |

## CLI Tests

| Command | Status |
|---------|--------|
| new-project | PASS |
| open-project | PASS |
| validate | PASS |
| compose-prompt | PASS |
| render-blender | Not directly tested (uses Blender) |
| render-svg | PASS |
| export | PASS |

## Test Evidence Files

| File | Description |
|------|-------------|
| tests/test_contract.py | 35 contract + semantic tests |
| tests/style/test_profiles.py | 19 style profile tests |
| tests/e2e/test_e2e.py | 9 E2E acceptance tests |
| tests/feasibility/blender_eevee_test.py | EEVEE render evidence |
| tests/feasibility/blender_cycles_test.py | Cycles render evidence |
| tests/feasibility/renderer_2d_test.py | 2D renderer evidence |
| tests/feasibility/ffmpeg_validation.py | FFmpeg evidence |
| tests/feasibility/integration_2d_3d_test.py | Integration evidence |
| tests/fixtures/*.json | 9 production fixtures |
| tests/fixtures/style_profiles/*.json | 8 style profile configs |

## CI Evidence

| Job | Platform | Status | Run ID | SHA |
|-----|----------|--------|--------|-----|
| production-contract | ubuntu-latest | PASS | 51594905265 | 4f48a47 |
| svg-ffmpeg-smoke | ubuntu-latest | PASS | 51594905265 | 4f48a47 |
| windows-contract | windows-latest | NOT TRIGGERED | — | — |

## Criterion 14 — Two LLM Providers

| Provider | File | Result | Identity Confirmed |
|----------|------|--------|-------------------|
| Provider 1 | docs/evidence/llm-responses/provider-1-response.json | SEMANTIC VALID | No (no provider_label/model_label) |
| Provider 2 | docs/evidence/llm-responses/provider-2-response.json | SEMANTIC INVALID | No (no provider_label/model_label) |

**Status: WAITING_FOR_USER_CONFIRMATION**


## Not covered by current CI

- Full end-to-end suite: NOT RUN.
- Blender EEVEE/Cycles real renders at current HEAD: NOT RUN in hosted CI.
- Eight-style final visual gallery and human approval: NOT RUN.
- Live Gemini generation, voice listening and human audio approval: NOT RUN.
- Fresh-machine installation: NOT RUN.

## Maraton paralel — rencana eksekusi finalisasi (audit 2026-12-25)

Semua workstream dijalankan hanya pada branch `main`, dengan integrasi serial dan validasi ulang pada setiap gerbang. Paralel berarti pembagian jalur kerja; tidak berarti beberapa commit bersamaan menulis file yang sama.

| Lane | Fokus | Deliverable / exit gate | Status |
|---|---|---|---|
| A — Project lifecycle | P1 project create/open/save/copy/reopen, import dan provenance, asset catalogue, job state/progress/cancel/resume | Fixture project dapat dibuka ulang dan direproduksi, source hash konsisten, job failure/recovery diuji | OPEN |
| B — Production contracts | P2 task contracts, prompt lineage/hash, import/responses, approvals, stale dependency, uncertainty | Jalur user-stepped dari brief → task outputs → canonical Production JSON dengan explicit approve/revise/reject | PARTIAL |
| C — Renderer/compiler | P3 mapping Production JSON ke typed renderer scene graph; Blender EEVEE/Cycles + SVG/Inkscape adapters | Tidak ada arbitrary code; fixture 2D, 3D, hybrid berhasil render dari satu manifest yang disetujui | OPEN |
| D — Style & assets | P4 delapan profil dengan material/camera/lighting/motion/typography/transition, provenance dan licence catalogue | Render gallery untuk delapan profil; dua prioritas education; visual acceptance per style | OPEN |
| E — Orchestrator & UI | P5 end-to-end job orchestration, preview/review, cancel/retry/resume, logs/manifests, desktop UI | Satu workflow sumber → prompt → JSON → approval → render → mix → export → evidence bundle | OPEN |
| F — Audio | Gemini TTS dan local fallback; SRT/timeline/mix/loudness; credential safety | Real Windows sample, sync/probe, listening review, loudness/true-peak report, explicit human approval | PARTIAL |
| G — Security & QA | P6 adversarial corpus, path confinement, import size/type checks, no-code policy, regression | Unit/contract/E2E/security tests on Linux+Windows, no blocker/severe finding | PARTIAL |
| H — Release | Fresh install, supported hardware profiles, dependency/license/NOTICE, user docs, packaging decisions | Reproducible clean-machine acceptance, license decisions, owner sign-off | OPEN |

### Order and parallel integration strategy

1. Gate 0 — baseline freeze: verify latest main SHA, clean tree on operator workstation, dependency/tool inventory, preserve the three authoritative docs. No cleanup/reset/force-push.
2. Wave 1 — independent foundations: run A, B, F and G in parallel in isolated file scopes; every lane adds tests and concise evidence. Avoid concurrent file edits; integrate sequentially.
3. Wave 2 — rendering backbone: C depends on stable B schemas; D depends on C stable adapter interfaces. Implement renderer graph and two priority profiles first, then remaining profiles using shared primitives.
4. Wave 3 — product workflow: E integrates A/B/C/D/F. Run complete E2E from neutral fixture, include cancellation/resume/retry and deterministic export manifest.
5. Wave 4 — acceptance: G runs full test matrix and adversarial tests; H performs clean-machine and target-workstation checks; collect actual screen/render/audio artifacts and approval records.
6. Wave 5 — release gate: release only when all exit criteria pass, reports and three authoritative docs agree, and owner explicitly approves release. Kota Numeria remains after finalization and a user-supplied exact source URL.

### Required automated gates

- Run the complete unittest discovery suite on supported Python versions; run all tests under tests/e2e explicitly so workflow omission cannot hide failures.
- Run all feasible renderer tests: tests/feasibility/renderer_2d_test.py, blender_eevee_test.py, blender_cycles_test.py, integration_2d_3d_test.py, and ffmpeg_validation.py.
- Validate all registered schemas, task IDs/versions, style × format × production-type compatibility and approval lifecycle.
- Add GitHub Actions coverage for E2E and safe renderer smoke tests where binaries are installable; do not represent mock tests as real Blender/LLM/TTS validation.
- Upload CI logs/artifacts and record exact commit SHA, run ID, platform, test count and exit code in docs/reports/TEST_EVIDENCE.md.

### Human/physical acceptance gates (cannot be replaced by mock CI)

- Run Kilo Code/Nemotron manually on representative non-thematic fixtures and record raw response hashes plus approve/revise/reject.
- Real Gemini TTS test using local credential slots on the user's machine only; never copy .env or print keys. Listen to Indonesian output and confirm subtitle/video sync.
- Render style gallery and actual hybrid video on target Windows hardware; visually check exact text, continuity, motion, colour, lighting, safe zones and output dimensions.
- Fresh-machine setup from documented steps, test Blender/Inkscape/FFmpeg discovery and export, and record performance/resource limits.
- Set project distribution licence, attribution/NOTICE and explicit decision on GPL-enabled FFmpeg; no binaries bundled before compliance approval.

### Stop conditions

Do not mark a lane DONE because its code exists. A lane passes only with tests + artifacts + human decisions where applicable. No deployment, no new branches, no database/cloud additions, and no Kota Numeria pilot before product acceptance.



## Implementation progress — execution session 2026-12-25

This is an implementation update, not a release sign-off.

### Changes committed to main
- `cinematic_studio/renderers/compiler.py`: added deterministic, schema+semantic validated Production JSON compiler to a renderer-neutral RenderPlan. It maps each shot's declared visual layers to renderer backend requirements, resolves exact fact display strings, preserves timeline/output metadata and emits a canonical SHA-256 source hash. Compilation requires facts/storyboard approval and separate audio approval by default; preview mode is inspection-only.
- `cinematic_studio/cli/main.py`: added `compile-production --file ... --output ...`; `--preview` explicitly bypasses approval only for non-rendering plan inspection.
- `cinematic_studio/renderers/svg_renderer.py`: exact text is XML-escaped; SVG ingestion rejects active elements, DTD/entities, external resource references, malformed SVG and oversized documents before Inkscape.
- `cinematic_studio/core/project.py`: project JSON/manifests now use atomic replacement; source intake enforces safe unique IDs, allowlisted source kinds, regular-file input, 1 GiB limit, deterministic project-relative copied paths, duplicate prevention and SHA-256 provenance.
- Added tests: `tests/test_production_compiler.py`, `tests/test_svg_security.py`, `tests/test_project_lifecycle_hardening.py`.
- CI contract jobs were expanded to include compiler, SVG-security and project-lifecycle tests on Linux/Windows.

### CI evidence
- Run [51735593368](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51735593368) on SHA `856db66`: SUCCESS, 3/3 configured jobs. Compiler and SVG security tests passed in Linux contract; Windows contract passed the then-current Windows test list; SVG/FFmpeg smoke passed.
- Run [51735664878](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51735664878) on SHA `7fd7537`: Linux and Windows contract jobs passed, including project lifecycle hardening on Linux; SVG/FFmpeg smoke was still in progress at the time of this update.
- Run [51735720335](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51735720335) on SHA `6d2137b`: queued at the time of this update; this run includes project lifecycle hardening in both contract job commands.
- CI has not yet proved the full E2E suite, Blender EEVEE/Cycles rendering, live Gemini TTS, human audio listening, all-style visual acceptance, fresh-machine installation or owner release approval.

### Wave status after this implementation slice
- Wave 1: PARTIAL — source intake/persistence hardened; AI workflow, audio contracts and security baseline exist. Real provider and operator acceptance still open.
- Wave 2: PARTIAL — compiler and SVG ingestion safety added; full Blender/SVG renderer adapters consuming RenderPlan and rendered eight-style gallery remain open.
- Wave 3: NOT COMPLETE — a complete one-command source→prompt→JSON→approval→render→audio→final-video orchestration is not yet implemented.
- Wave 4: PARTIAL — expanded CI tests pass on the evidenced revisions; full E2E, Blender, human visual/audio and hardware checks remain open.
- Wave 5: NOT COMPLETE — clean-machine, dependency/license decisions, packaging and owner sign-off remain open.

No release, deployment, external account access or Kota Numeria pilot is authorized or implied.


## Final execution checkpoint — 2026-12-25

- Latest code verification run: [51735720335](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51735720335), commit `6d2137b9fd056bf22f6ab9e133dbef0942e93c37`, **SUCCESS 3/3 jobs**.
- Linux contract job: PASS, including Production compiler, SVG security and project lifecycle hardening tests.
- Windows contract job: PASS, including Production compiler, SVG security and project lifecycle hardening tests.
- SVG/FFmpeg smoke job: PASS.
- Current branch HEAD may be ahead of this tested code SHA by documentation-only commit(s); no source-code changes were made after the tested code commit in this checkpoint.

### Acceptance conclusion

Wave 1 remains PARTIAL (project/source intake hardening and contract foundations implemented; real Gemini/operator acceptance remains open). Wave 2 remains PARTIAL (deterministic Production JSON compiler and hardened SVG ingestion implemented; production renderer adapters consuming RenderPlan and full eight-style rendered gallery remain open). Wave 3 NOT COMPLETE (no single integrated source-to-final-video orchestrator). Wave 4 PARTIAL (CI green on Linux and Windows for configured contracts and SVG/FFmpeg smoke; full E2E, real Blender, live TTS, visual/audio and physical-device acceptance remain open). Wave 5 NOT COMPLETE (clean-machine acceptance, license decisions, packaging and owner sign-off remain open).

The successful CI result is not a release approval. Do not claim 100% completion or release readiness.


## W1–W5 adapter and integration tests — 2026-12-25

- Added unit tests for trusted Blender script payload encoding, allowlisted
  engine/palette validation, frame stitching, mixed-shot Blender layer use,
  SVG overlay generation and the mocked unified production runner.
- Added Blender worker tests for clean output directories, PNG signatures,
  exact frame count and cleanup of partial output before retry.
- Added install metadata test for Python version, runtime dependencies and
  console entry point.
- Added CI steps to install the editable source checkout and invoke
  cinematic-studio --help on Linux and Windows.
- Mocked renderer tests are contract evidence only; no real Blender scene
  render or human visual review is claimed by these tests.


## Latest CI run 51738966533 — 2026-12-25

- Tested code SHA: `2f0e402d3b4788d09bc3d8cb8e53abac2f57e01d`
- Overall result: SUCCESS, 3/3 jobs.
- Linux contract suite: 182 tests PASS.
- Windows contract suite: 182 tests PASS.
- Linux SVG/FFmpeg smoke: PASS.
- Editable install, CLI help and desktop UI syntax compile: PASS on Linux and Windows.
- Additional tests cover three-layer FFmpeg composition, reviewed-WAV mux validation,
  audio approval preflight and final composite manifest path.
- Blender worker tests use a mock process; no real Blender scene render is included.

Acceptance remains partial pending physical Blender, visual/audio, TTS and clean-machine tests.


## Orchestrator and desktop workspace CI — 2026-12-25

- Run: 51761068797
- Tested code SHA: c83d60f73144e11a26079c91bdefd19a4a50f216
- Overall result: SUCCESS, 3/3 jobs.
- Windows contract: 189 tests PASS.
- Linux contract: 189 tests PASS.
- Linux SVG/FFmpeg smoke: PASS.
- Coverage includes durable job persistence, retry in fresh attempts, interrupted-process recovery, source hash immutability, orphaned attempt directory avoidance, job-ID traversal rejection, safe argv construction, manual LLM GUI module syntax, Gemini TTS GUI module syntax, and desktop/orchestrator py_compile.
- This CI run does not launch the Tkinter window, render a real Blender scene, call Gemini live, listen to audio, or perform human visual acceptance. The Windows runner contract is not the user's physical Windows laptop.
- A separate run 51761012587 on GUI/audio implementation SHA fccb080 also completed SUCCESS, 3/3 jobs.

Product acceptance remains open for user-workstation GUI operation, actual Blender EEVEE/Cycles render through the orchestrator, live Gemini TTS and listening review, eight-style human visual review, clean-machine packaging, licensing/SBOM and owner release approval.
