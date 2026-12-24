# BUILD_AND_QA_SPEC.md
# Cinematic JSON Blender Studio — Build and QA Specification
Updated: 2026-12-24

## 1. Delivery rule
Build the smallest complete local product first. Prefer a working end-to-end vertical slice over broad but disconnected features. Human visual review is scheduled after first automated product acceptance; it does not replace automated checks and is not an initial delivery blocker.

## 2. Implementation standards
- Work only on GitHub repository `koenbroto25/cinematic-json-blender-studio`, branch `main`.
- Keep exactly three authoritative project-planning/specification documents: `MASTER_ROADMAP.md`, `TECHNICAL_ARCHITECTURE.md`, and `BUILD_AND_QA_SPEC.md`.
- No database, user login, registration or cloud GPU.
- Use local filesystem persistence and local Blender/FFmpeg execution.
- Reuse existing engines and add-ons; no custom 3D engine, animation engine, rig system, encoder or full timeline editor.
- Use small modules, explicit interfaces, stable IDs, typed data and versioned JSON contracts.
- Keep secrets, personal media and unlicensed assets out of the public repository.
- Add automated tests alongside each feature; never defer all QA until the end.
- Use atomic file writes, safe path resolution and structured logs.
- Do not silently swallow errors or label partial output as success.

## 3. Initial repository audit/build sequence
1. Inspect repository tree, commit history, branch list and existing CI before changing files.
2. Confirm only `main` is used and preserve any user-created content.
3. Identify available runtime/toolchain and choose the smallest suitable UI framework/packaging path.
4. Audit candidate OSS dependencies for maintenance, license, supported Blender version, install procedure and demo reproducibility.
5. Establish lint, format, static/type checks, unit tests and CI.
6. Build an initial vertical slice: import JSON → validate → create local project/job → invoke Blender → render one shot/frame → encode output with FFmpeg → inspect output metadata.
7. Expand style families, assets, character continuity and resilience after the vertical slice is green.

## 4. Code quality requirements
- Format and lint checks run in CI.
- Static/type checks run where supported.
- Unit tests cover pure logic and all schema/semantic validation rules.
- Integration tests use temporary project directories and fixture assets.
- External process invocations use argument arrays, timeouts and captured logs; never concatenate untrusted JSON into shell commands.
- Blender worker scripts fail nonzero on required output errors.
- Cache keys include all render-affecting inputs and tool versions.
- Runtime reports include relevant dependency versions and local GPU/CPU detection.
- User-facing diagnostics state the problem, affected file/shot and an actionable correction.

## 5. Test layers and required assertions
### Unit
- JSON schema version and required fields.
- Stable ID uniqueness and referential integrity.
- Frame/time conversions and shot ordering.
- Exact content preservation for text, dates, currency and numeric labels.
- Safe project-relative paths and path traversal rejection.
- Asset license metadata completeness.
- Render job state transitions and cache key determinism.

### Integration
- Create/open/save/copy/reopen local project.
- Import references and resolve assets.
- Validate blueprint and produce machine-readable report.
- Start Blender worker, capture process output and confirm expected frames.
- Retry a failed shot while preserving completed shots.
- Assemble shots/audio through FFmpeg.
- Probe final video metadata and verify expected stream properties.

### Visual/technical heuristics
- Detect all-black/all-blank frame sequences.
- Detect missing frames, wrong resolution, bad frame rate and unexpected duration.
- Check configured text bounding boxes/safe margins where geometry is available.
- Check required scene/layer/object identifiers are present in render metadata or scene inspection.
- Report heuristic limits clearly. These checks cannot prove that a film is beautiful, emotionally effective or artistically coherent.

### Audio
- Verify expected audio streams and duration.
- Check synchronization within configured tolerance.
- Check peak/clipping policy and silence where dialogue is expected.
- Confirm subtitles/captions align with specified time ranges.

### Resilience
- Interrupt a multi-shot job and resume.
- Re-run a failed shot without re-rendering completed shots.
- Recover from missing Blender/FFmpeg executable with actionable diagnostics.
- Detect stale cache after blueprint, asset or tool-version changes.
- Ensure corrupt/incomplete outputs are not marked complete.

## 6. Benchmark acceptance matrix
All benchmarks are required for final acceptance. Store fixture inputs and machine-readable reports; avoid including copyrighted film assets.

| ID | Scenario | Mandatory pass condition |
|---|---|---|
| B01 | Exact figures/currency | Rendered strings exactly match source values; zero mismatch |
| B02 | Indonesian text | Unicode, punctuation, line breaks and diacritics preserved |
| B03 | Charts/tables | Deterministic values, labels and ordering match fixture |
| B04 | Character continuity | Same character ID resolves to same canonical asset across shots |
| B05 | Camera movement | Requested movement and frame range execute without missing frames |
| B06 | Rigged animation | Rig/action loads and expected frame output is produced |
| B07 | Cinematic environment | Required set, lighting and material references exist and render |
| B08 | Hybrid composition | Layer timing and frame count match shared timebase |
| B09 | Audio | Required audio streams and subtitle timing pass configured sync tolerance |
| B10 | Render recovery | Interrupted job resumes; completed outputs remain valid |
| B11 | Reproducibility | Blueprint, assets, tool versions and settings are recorded and cache invalidation behaves correctly |
| B12 | Multi-format | 16:9, 9:16 and 1:1 exports pass technical metadata checks |

## 7. Final acceptance gates
A release is acceptable only when:
- [ ] Fresh local setup instructions work on a clean supported machine.
- [ ] Local JSON-to-Blender-to-FFmpeg end-to-end flow passes.
- [ ] JSON/schema and semantic validation tests pass.
- [ ] Exact text and numeric content have zero mismatches.
- [ ] All asset bundles have complete provenance/license metadata.
- [ ] All five visual style families render at least one accepted fixture.
- [ ] All B01–B12 benchmarks pass, or an explicitly scoped unsupported item is removed from the product claim and roadmap with a documented decision.
- [ ] Render retry/resume and project persistence pass.
- [ ] Output metadata, audio/video synchronization and technical visual heuristics pass.
- [ ] CI is green on the release commit.
- [ ] Public repository contains no secrets or assets without redistribution rights.
- [ ] Vercel deployment (if used) hosts UI/distribution only and is verified separately from local rendering.
- [ ] Roadmap marks 100% only when all required leaf tasks and gates are actually complete.

## 8. CI policy
- Run checks on pushes to `main`; no feature branch requirement.
- CI should be lightweight and deterministic; large Blender render tests may be split into a local integration/benchmark command if CI runners cannot provide Blender/GPU.
- CI must still run schema, unit, lint/type and packaging tests.
- Report unavailable hardware-dependent tests as NOT RUN, never PASS.
- On a failed run: inspect job logs, fix root cause, rerun failed jobs and rerun the relevant full regression. Wait for final CI status before marking tasks complete.

## 9. Local development and release commands
Exact commands will be added after the initial scaffold and toolchain are chosen. The product must provide a single documented setup path and predictable commands for:
- environment diagnostics;
- install/setup;
- application start;
- project validation;
- local Blender render;
- FFmpeg assembly/export;
- unit/integration tests;
- full acceptance suite;
- packaging/release.

## 10. Evidence and roadmap discipline
Every completed task in `MASTER_ROADMAP.md` must cite concrete evidence in plain text: commit SHA, CI run/result, test command/result, output file or reproducible manual check. A code file existing is not sufficient evidence that its behavior works. Keep current blockers visible and update progress after each meaningful implementation batch.

## 11. Initial known gaps
At initial creation, no app scaffold, CI pipeline, schema, worker, renderer integration or acceptance benchmark implementation has been verified. These are pending, not complete.
