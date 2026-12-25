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
