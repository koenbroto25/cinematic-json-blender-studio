# MASTER_ROADMAP.md
# Cinematic JSON Blender Studio — Master Product Roadmap
Updated: 2026-12-24
Repository: https://github.com/koenbroto25/cinematic-json-blender-studio
Authoritative branch: `main`

## 1. Product vision

Build a local-first cinematic movie production studio that translates a simple user input—prompt, reference images and optional source files—into a beautiful, coherent and technically valid movie.

The first product slice is **Hybrid 2D + 3D Cinematic Data Explainer**:
- Blender 3D environments, objects, camera movement, lighting, materials and animation.
- Deterministic 2D graphics for exact text, numbers, charts, tables, diagrams and labels.
- Original reference images preserved as assets or used as explicitly declared visual references.
- One frame-accurate timeline, composition and FFmpeg finalization.

The product must not force a choice between visual quality and information accuracy. It is a cinematic production studio with precise information—not animated slides, not a generic AI video generator, and not a replacement for Blender.

## 2. Simple user workflow

1. Enter a natural-language prompt.
2. Add one or more reference images.
3. Optionally add source material (CSV, JSON, spreadsheet, PDF or supported files).
4. Choose a movie style. During MVP, Hybrid 2D + 3D Cinematic is the only production preset.
5. AI prepares a creative brief and storyboard.
6. User reviews/approves storyboard and uncertain extracted information.
7. Render locally, preview, run automated QA and export the movie.

Do not expose Blender, JSON Schema, FFmpeg or model parameters as mandatory user decisions. The app must also import externally authored JSON (for example, created with ChatGPT or Gemini) without another AI request.

## 3. Non-negotiable rules

### Repository/governance
- [x] Public repository: `koenbroto25/cinematic-json-blender-studio`.
- [x] Only authoritative branch: `main`. Never create/use feature, staging, preview or parallel branches.
- [x] Exactly three authoritative planning/specification documents: `MASTER_ROADMAP.md`, `TECHNICAL_ARCHITECTURE.md`, `BUILD_AND_QA_SPEC.md`. Do not add further roadmap/specification documents.
- All work and verification occur in this repository and `main`; preserve user content.
- Inspect repository tree, latest commit, CI and current changes before each work batch.
- Update this roadmap after every meaningful implementation batch with commit, evidence, blockers and honest progress.
- Never mark a task complete merely because a file exists or an attempt was made.

### Product/runtime
- Local-first: project files, original assets, renders and outputs live on local filesystem.
- No database, login, registration, user/account management or cloud GPU.
- Blender is the 3D production/render engine; FFmpeg is post-production and encoding.
- 2D renderer is a companion graphics engine, not a replacement for Blender.
- No custom 3D engine, rigging engine, encoder or unnecessarily broad video editor.
- Render on user's local CPU/GPU; report hardware capability/fallback honestly.
- Vercel, if used, is final-stage static UI/product distribution/documentation only. It must never be represented as hosting Blender or accessing local GPU.
- No deployment before product acceptance and explicit release approval.
- Human visual review follows first automated product acceptance; it never replaces or overrides failed automated checks.

### AI/data integrity
- **Manual LLM First** is the MVP mode: app composes versioned prompts/context/schema; user copies them to an LLM of choice and pastes/imports returned JSON. No app API key or paid API call is required.
- External free tiers/quotas are not guaranteed by the product.
- Integrated APIs are optional future adapters, disabled by default until product validation and explicit owner approval.
- AI interprets creative intent, analyzes references, proposes storyboard and produces declarative production JSON.
- AI is never the source of truth for figures, dates, amounts, labels, names or source facts.
- Exact content is read from source files and preserved by deterministic application code/renderers.
- Never use generative pixels/video for exact text or numbers.
- All AI output is schema-constrained and then deterministically validated.
- Uncertainty is explicit; never silently guess.
- AI must not generate executable Blender Python or arbitrary code. It returns declarative JSON only; trusted adapters map allowlisted fields to renderer operations.
- No prompt, image or source file is sent to an AI provider without clear disclosure and affirmative user consent. Local-only import/render remains available without AI.

### OSS/licensing
- Reuse maintained, compatible OSS only after source, license, maintenance, dependency, installation, test and benchmark audit.
- Track provenance/license for code, add-ons, fonts, HDRIs, models, textures, sounds, images and bundled assets.
- Never bundle assets with unknown/incompatible rights.
- Project license remains undecided until dependency/distribution audit.

## 4. Progress accounting and current state

- `[ ] PENDING`: not started/no evidence; `[~] IN PROGRESS`: started/not accepted; `[x] DONE`: implementation and verification complete.
- Documentation completion is not product completion.
- Product implementation progress counts only verified implementation leaf tasks. Current application implementation baseline: **0%**. The machine-readable schema and isolated feasibility tests are G0 artifacts, not app implementation.
- A test not run is `NOT RUN`, never `PASS`.
- Repository is public, default branch `main`, with push/admin access. It was initially empty.
- Three planning documents exist. A versioned production JSON schema and isolated contract/SVG smoke tests exist. G0 CI workflow is enabled and passed both Linux jobs (run 51594905265). No app scaffold, AI integration, Blender worker, Windows renderer pipeline or release has been accepted.
- MVP style selected: Hybrid 2D + 3D Cinematic. Model choices are documented but require live API/quality/cost tests.

## 5. MVP scope and first benchmark

One end-to-end workflow: prompt + reference image(s) + optional source data → AI brief/storyboard → user approval → validated production JSON → Blender 3D + deterministic 2D → composition → FFmpeg MP4 → automated QA.

First fixture: fictional-city economic explainer using synthetic data:
- 15 seconds, 1920×1080, 24 fps, 360 frames.
- Opening, data story, key statistics and closing.
- Cinematic 3D city/environment, camera movement, lighting and animated geometry.
- 2D chart/diagram, exact text, numeric overlays and labels.
- At least one reference image; CSV/JSON fixture with known expected values.
- Audio optional in first slice but timeline remains audio-ready.

Not required in MVP: character generation/complex rigging/lip sync; every style/aspect ratio; generative video; cloud rendering; full timeline editor; collaboration/accounts/database; exact reconstruction of unseen 3D geometry from one still; full voice/music generation.

## 6. Roadmap phases

### P0 — Product contract, governance and feasibility
- [x] P0.1 Verify repo owner/name, public visibility, default `main`, write access.
- [x] P0.2 Confirm initially empty repository.
- [x] P0.3 Establish three authoritative planning/spec documents.
- [x] P0.4 Review product constraints, MVP scope, AI roles/prompts/parameters and acceptance gates; updated to Manual LLM First.
- [~] P0.5 Core runtime license/maintenance desk audit recorded: Blender GPL (bpy-based adapter scripts must be GPL-compliant when distributed); Motion Canvas MIT but stable package 3.17.2 is old and repo release cadence warrants deferral; Inkscape GPL; FFmpeg LGPL by default with optional GPL components. Full transitive dependency, asset/font and distribution legal review remains pending.
- [~] P0.6 Runner inventory and partial fallback installation: Debian 13, Node 22.16.0/npm 10.9.2, Python 3.13.5, Inkscape 1.4, FFmpeg/ffprobe 7.1.5. Blender absent; package install metadata/network fetch unavailable in runner. Windows target NOT RUN.
- [~] P0.7 SVG fallback proved 24 RGBA PNG frames at 1920×1080/24 fps, transparent alpha, exact numeric strings and FFmpeg composition to H.264. Blender output and cross-renderer color/alpha parity NOT RUN.
- [ ] P0.8 EEVEE vs Cycles same-scene benchmark; NOT RUN (Blender unavailable).
- [ ] P0.9 Two real external LLM interfaces manual prompt-copy/response-import; NOT RUN. Local JSON contract round-trip tests pass, but are not a two-provider test.
- [~] P0.10 Provisional toolchain policy recorded: Node 26 LTS target (not installed in runner), Blender 5.2.5 LTS/Python 3.13 target, Inkscape SVG CLI fallback, system FFmpeg, JSON Schema 2020-12 v1.0.0.
- [~] P0.11 Motion Canvas deferred; SVG + Inkscape CLI selected as provisional 2D fallback after Linux smoke test. Windows reproducibility and visual parity with Blender remain open.
- [~] P0.12 FFmpeg 7.1.5: 24-frame 1920×1080/24fps H.264 composition/probe passed. Runner build has --enable-gpl and --enable-libx264; not approved for bundling. Target Windows build and distribution license decision NOT RUN.
- Exit: architecture decisions have reproducible evidence; unresolved choices remain explicit.

### P1 — Simple local project/input workflow
- [ ] P1.1 Minimal UI: prompt, reference images, optional source files, one MVP style choice.
- [ ] P1.2 Create/open/save local project.
- [ ] P1.3 Preserve original inputs read-only with hashes/metadata.
- [ ] P1.4 Preview images and declare Preserve, Reference or Recreate treatment.
- [ ] P1.5 Local manifest, asset browser, job progress/cancel/logs.
- [ ] P1.6 Safe paths, atomic writes, backup/recovery and portable reopen.
- Exit: project can be copied/reopened without database/login/cloud storage.

### P2 — AI interpretation and canonical contract
- [ ] P2.1 Build provider-neutral prompt composer and copy/export prompt packets.
- [ ] P2.2 Build response paste/import, JSON parsing, schema/semantic validation and bounded repair prompt.
- [ ] P2.3 Make external image/file attachment explicit and user-controlled.
- [ ] P2.4 Versioned prompts: intent, image analysis, storyboard, scene specification, visual QA.
- [ ] P2.5 Versioned canonical Production JSON Schema with local strict parsing/schema and semantic validation (external LLM structured output optional, never assumed).
- [ ] P2.6 Stable IDs, integer-frame timing, exact display strings, calculation values, provenance and uncertainty.
- [ ] P2.7 Source extractors/OCR; extracted values remain unverified until reconciled/user-confirmed.
- [ ] P2.8 Deterministic schema, semantic, provenance, asset, timeline and renderer validation.
- [ ] P2.9 Import external JSON without AI request.
- [ ] P2.10 Record model/prompt/schema versions, request metadata, source hashes and approved snapshot.
- Exit: prompt/reference yields reviewable storyboard and valid JSON; ambiguity surfaced; source values unchanged.

### P3 — Hybrid renderer feasibility/production
- [ ] P3.1 Detect Blender version, engine, GPU/CPU and capabilities.
- [ ] P3.2 Trusted allowlisted Blender background worker; no arbitrary AI/JSON code.
- [ ] P3.3 3D adapter for environment, objects, camera, lighting, materials, animation.
- [ ] P3.4 Evaluate Motion Canvas for 2D typography/charts/diagrams; adopt only after install/export benchmark.
- [ ] P3.5 SVG/Blender-text fallback if Motion Canvas fails.
- [ ] P3.6 Shared frame timebase, dimensions, color space, alpha convention, safe areas.
- [ ] P3.7 Render image sequences with per-shot manifests.
- [ ] P3.8 Benchmark Blender compositor/VSE versus FFmpeg composition.
- [ ] P3.9 Preview/final profiles, cache, retry, resume and diagnostics.
- Exit: one hybrid scene renders in sync with no missing frames or text corruption.

### P4 — Visual quality and image fidelity
- [ ] P4.1 License-cleared cinematic environment/prop fixture library.
- [ ] P4.2 Camera grammar, lighting, materials, depth, motion and transitions.
- [ ] P4.3 Screen-space and world-space graphics.
- [ ] P4.4 Preserve/Reference/Recreate implementation.
- [ ] P4.5 Font discovery/fallback, Unicode and Indonesian locale tests.
- [ ] P4.6 Visual continuity checks.
- Exit: hybrid movie is intentionally cinematic while information remains legible/accurate.

### P5 — End-to-end MVP acceptance
- [ ] P5.1 Prompt/image/data → AI brief/storyboard → approval → Production JSON.
- [ ] P5.2 Production JSON → Blender + 2D → composition.
- [ ] P5.3 FFmpeg MP4/H.264 and metadata report.
- [ ] P5.4 MVP fixtures, accuracy checks and renderer regression.
- [ ] P5.5 Reopen/rerender approved snapshot.
- Exit: first Hybrid 2D + 3D Cinematic Data Explainer passes mandatory gates.

### P6 — Audio/post
- [ ] P6.1 Pin documented FFmpeg build/codecs.
- [ ] P6.2 Voiceover/music/ambience/subtitle contracts.
- [ ] P6.3 Mixing, normalization, clipping and sync checks.
- [ ] P6.4 Thumbnail, metadata, render report and portable delivery.
- Exit: audio does not break frame/time synchronization.

### P7 — Resilience, QA and performance
- [ ] P7.1 Unit/integration/Blender/2D/FFmpeg tests.
- [ ] P7.2 Exact text/value/date/label/chart regression.
- [ ] P7.3 Image fidelity/transformation tests.
- [ ] P7.4 Black/blank/missing frame, clipping, contrast and safe-area checks.
- [ ] P7.5 Crash/retry/resume/cache/corruption tests.
- [ ] P7.6 AI prompt/model/schema evaluation; model upgrades require regression.
- [ ] P7.7 Dependency/security/provenance/license audit.
- [ ] P7.8 Render speed/resource/quality benchmark.
- Exit: all mandatory automated gates pass; artistic review is separate.

### P8 — Release and later style expansion
- [ ] P8.1 Fresh-machine local install and diagnostics.
- [ ] P8.2 User docs/troubleshooting.
- [ ] P8.3 Reproducible MVP package.
- [ ] P8.4 Public repo secret/private-media/license review.
- [ ] P8.5 Explicit release approval.
- [ ] P8.6 Optional Vercel static UI/distribution only; verify no remote rendering.
- [ ] P8.7 After MVP, add standalone 2D motion-graphics style.
- [ ] P8.8 After MVP, add 3D animated-film and realistic-cinematic presets.
- [ ] P8.9 After MVP, expand hybrid styles, characters, assets and aspect ratios.
- Exit: MVP accepted; later styles separately scoped/tested.

## 7. Mandatory MVP acceptance

- Exact source text/display strings: 100% match.
- Required numeric values/units: 100% match.
- No invented facts; missing/ambiguous data blocks approval or is visibly marked.
- Chart geometry/labels match source values and declared scale.
- Original assets unchanged; hashes match; transformations declared.
- Shared timeline produces expected frame count/order/duration.
- No missing, duplicate or corrupt required frames.
- Text visible, legible, within safe areas and not unintentionally occluded.
- Final video resolution/FPS/duration/streams correct.
- Project reopens/rerenders from approved Production JSON.
- AI refusals, timeouts, truncation and invalid outputs fail safely.
- No unapproved external upload; consent recorded.
- All mandatory CI/local acceptance tests pass.

## 8. Parallel workstreams and execution rules

A: UX/local projects (P1). B: AI/contract (P2). C: Blender worker (P0/P3). D: 2D renderer/composition (P0/P3). E: assets/visual fidelity (P4). F: FFmpeg/QA/release (P5–P8).

Analysis and independent tasks can be parallelized; writes to same file/path and commits to `main` are serialized. No dependent implementation on untested interfaces.

Before each batch inspect `main`, tree, commit, CI and changes. Implement thin vertical slices, add tests, wait for CI and hardware tests, fix failures and rerun affected regression. Update roadmap with exact SHA, CI/test evidence and recalculated progress. No branch creation. No deployment before acceptance and explicit approval. Never claim 100% without evidence.

## 9. Decisions and unresolved proofs

Decided: Hybrid 2D + 3D Cinematic MVP; fictional-city 15-second test; Blender; FFmpeg; Manual LLM First, provider/model-neutral prompt-copy-response-import loop; integrated API optional later; Motion Canvas candidate; SVG/Blender text fallback; local filesystem; no DB/login/cloud GPU; one repo/branch; three authoritative docs.

Must be proven: Motion Canvas maintenance/install/export; Blender/2D frame/alpha/color consistency; EEVEE/Cycles quality/performance; manual LLM interoperability and JSON round-trip; FFmpeg build/license/composition; assets/fonts/add-on licenses; Windows/local hardware packaging and reproducibility.

## 10. Changelog

- 2026-12-24: Initial repository governance and roadmap established.
- 2026-12-24: Refined to Hybrid 2D + 3D Cinematic MVP; documented simple workflow, AI provider/model, consent, deterministic data rules, first fixture and staged gates. P0.4 documentation gate complete. No app implementation is claimed.


### Phase 0 execution evidence — 2026-12-24
- Repository inspected: public, default branch main, exactly three authoritative Markdown files, no application scaffold, no test suite and no GitHub Actions workflow.
- Current docs revision: Manual LLM First policy is now reflected across roadmap, architecture and build/QA specification.
- Blender desk research: 5.2 LTS is supported through July 2028; official release listing also shows 5.2.5 LTS and 5.3 stable. No target-machine install/render performed.
- Motion Canvas desk research: MIT license confirmed in package metadata; latest stable package shown as 3.17.2 (Dec 2024), while release page exposes 3.18 alpha. Official docs describe PNG image-sequence export and integer FPS, but transparent alpha, headless reproducibility and Unicode parity remain unproven. Treat as conditional candidate, not adopted dependency.
- FFmpeg desk research: LGPL 2.1+ baseline with optional GPL components; exact executable build, enabled libraries and H.264 encoder licensing remain unverified.
- CI: no workflow runs exist. No tests were run; no PASS is claimed.
- Phase 0 remains IN PROGRESS. Hardware-dependent G0 checks require the target Windows machine and must not be marked complete based on desk research.


### Phase 0 local-runner evidence — 2026-12-24
- Isolated environment: Debian Linux x86_64; Node 22.16.0; npm 10.9.0; Python 3.13.5; FFmpeg/ffprobe 7.1.5.
- Blender executable: NOT FOUND; Blender render and EEVEE/Cycles tests are blocked in this runner.
- FFmpeg build includes --enable-gpl and --enable-libx264. A one-second synthetic H.264 MP4 encoded successfully; ffprobe confirmed H.264, yuv420p, 320×180, 24/1 fps and 1.0-second duration. Runner-only evidence; not target Windows acceptance or a license-cleared distributable build.
- Motion Canvas was not installed; clean install/export/alpha/Unicode tests remain NOT RUN.
- CI has no workflow runs. No application test suite exists. Phase 0 remains IN PROGRESS.


### Phase 0 execution evidence — 2026-12-24 (runner verification batch)
- Environment: Debian 13 x86_64; Node 22.16.0; npm 10.9.2; Python 3.13.5; Inkscape 1.4; FFmpeg/ffprobe 7.1.5. This is an isolated Linux runner, not the user's Windows machine.
- Installation: Inkscape was already available and successfully executed. Blender was absent. apt package metadata was empty; package-index update timed out and direct official Blender archive download failed. No claim that Blender was installed.
- 2D fallback: 24 SVG-generated RGBA PNG frames rendered at 1920×1080; 24/1 fps sequence; transparent background and translucent foreground verified; exact strings Rp1.250.000, 12,75%, 0,005, 01/02/2026 retained in SVG source. FFmpeg composited over deterministic background and ffprobe verified H.264, 1920×1080, yuv420p, 24/1 fps, 24 frames. Source alpha is preserved in PNG; final yuv420p H.264 is opaque after compositing by design.
- Reproducible test added at tests/feasibility/svg_ffmpeg_smoke.py; it passed in this runner.
- Contract: schemas/production.schema.json v1.0.0 (Draft 2020-12) and fixture added. Seven Python contract tests passed: valid fixture, invalid FPS denominator rejection, unknown/executable field rejection, exact-string round-trip, fact-reference resolution, 360-frame/24fps arithmetic, and nested frame ranges.
- License/maintenance audit: Blender GPL; bpy-based scripts using Blender Python API require GPL-compliant distribution when shared. Motion Canvas packages are MIT, but current stable package 3.17.2 is old and GitHub release history has no newer stable release; defer adoption. Inkscape is GPL and used as external CLI in the fallback. FFmpeg is LGPL v2.1+ by default; this runner's build enables GPL and libx264, so do not bundle it. H.264 patent/commercial licensing is a separate review.
- Node.js target: Node 26 Active LTS is selected as target baseline; runner has Node 22 and therefore has not validated target Node version.
- NOT RUN: Blender installation/render, EEVEE vs Cycles, 3D/2D shared timebase and color/alpha parity, Windows installation, two real external LLM interfaces. G0 remains IN PROGRESS; no parallel app workstreams may start until these gates pass.

- CI verification: GitHub Actions run 51594905265 completed SUCCESS on commit 4f48a479d63e770a33fcefa82257e465c9debe10; production-contract and svg-ffmpeg-smoke jobs both SUCCESS. Run URL: https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51594905265
