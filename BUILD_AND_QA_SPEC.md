# CONTROLLING QA ADDENDUM — LAPTOP VISUAL ACCEPTANCE BEFORE VM
Updated: 2026-12-27

The next acceptance target is the owner's Windows laptop, not cloud staging. QA must prove the complete local workflow and a representative full-duration production render using the installed Blender/Python/FFmpeg toolchain and curated, licence-attributed assets. A green CI run, mocked provider test, short frame smoke test, successful process exit or syntactically valid MP4 does not satisfy visual acceptance.

Required evidence: exact commit and tool versions; preflight output; API/worker startup; browser submission and job lifecycle; reopenable .blend; render manifest and checksums; ffprobe metadata; final MP4; logs; and owner review of composition, asset quality, lighting, animation, camera, transitions, typography and audio. Defects must be recorded and corrected before the owner is asked to approve migration to VM/cloud. No VM provisioning, deployment or paid resource is authorized by this QA addendum.

See [Local Production Trial Audit](docs/reports/LOCAL_PRODUCTION_TRIAL_AUDIT.md).

---

# AUTHORITATIVE CLOUD-FIRST BUILD & QA POLICY — 2026-12-27

**Status: CONTROLLING.** This section supersedes historical local-first, desktop-only, local-render and target-laptop acceptance instructions below.

## Product acceptance target

The accepted product must run through a browser while all consequential execution occurs in cloud services. No local Blender, Python, Inkscape, FFmpeg, local filesystem or local GPU is required for normal use or acceptance.

## Evidence classes

- **CI:** unit, contract, schema, security regression, container build and deterministic hosted smoke. CI is necessary but is not cloud production acceptance.
- **Cloud staging:** authenticated browser flow, project persistence, object-store upload/download, durable job queue, actual cloud Blender render, native .blend save/reopen on a cloud worker, FFmpeg MP4 generation, ffprobe validation, browser playback/download, and failure recovery.
- **Live provider:** exact Nemotron/NVIDIA NIM endpoint/model capability probe and approved bounded task using protected credentials. Mock provider tests never count as live inference.
- **Human review:** visual/animation/audio/creative acceptance of actual staging artifacts and explicit owner approval.

## Mandatory cloud acceptance gates

1. Browser authentication and per-user/project/job/artifact authorization.
2. Project/source/asset persistence through managed database and object storage.
3. Durable queue with idempotency, leases, heartbeats, progress, timeout, cancellation, retry, recovery and dead-letter handling.
4. Version-pinned, isolated cloud worker executing native Python + Blender and producing real frames and a reopenable .blend.
5. Cloud FFmpeg/ffprobe producing and validating the final MP4 and any approved audio/subtitle streams.
6. Immutable output upload, checksum verification and browser playback/download.
7. Real asset resolution by stable ID/version/checksum, with licence and quarantine controls.
8. Live Nemotron evidence when authorized; bounded tools, human approval, budgets and traceability.
9. Worker termination/restart, duplicate submission, queue saturation, storage/database outage, backup/restore and load/cost tests.
10. Independent security review, operational observability, runbooks and owner release approval.

A passing Docker build, mocked provider, local render, CI Blender smoke, generated manifest or existing MP4 is not a substitute for the cloud staging evidence above.

## Cloud safety and deployment boundaries

- Use isolated non-production staging with a documented cost ceiling and automatic spend/job limits.
- Do not place Blender rendering in a short-lived serverless request function; use persistent/container-capable workers.
- Keep secrets in a cloud secret manager or workload identity; never commit or log credentials.
- No production deployment, production database change, public publishing, domain cutover or paid cloud provisioning without explicit owner approval.
- No laptop acceptance requirement. Local developer checks may supplement CI but cannot satisfy online acceptance.

## Current baseline

The 2026-12-27 Marathon 0 audit records a single-node FastAPI + SQLite + shared-volume pilot, not a hosted multi-user service. Current CI passed 6/6 jobs on baseline SHA `5498f509358ddf7b5ec9ce7973fb2346f717e0ab`; this does not prove cloud staging exists. See [Marathon 0 Baseline Audit](docs/reports/MARATHON_0_BASELINE_AUDIT.md).

## Marathon 1 — Cloud contract QA gate

The Cloud Contract v1 implementation is covered by `tests/test_cloud_contracts.py` and the Draft 2020-12 schema at `schemas/cloud-job-envelope.schema.json`. G0 Linux and Windows contract jobs execute this suite.

Required contract cases include:

- canonical envelope serialization/deserialization and exact version handling;
- rejection of unknown fields, malformed identifiers, non-canonical UUIDs and timezone-naive timestamps;
- object URI scheme, bucket/key normalization, traversal/encoded traversal, credential/query/fragment/port rejection;
- SHA-256, content type and non-negative size validation;
- asset licence gate and duplicate asset pin rejection;
- bounded retry attempts/backoff and worker profile/capability validation;
- happy-path, retry, cancellation, invalid-transition and terminal-state protections;
- JSON Schema self-validation and valid/invalid fixture checks.

Passing this suite proves only the shared data contract. It does not prove queue durability, storage adapter correctness, authentication, worker isolation, provider connectivity, cloud deployment or online render acceptance. Those require adapter-specific integration and staging evidence.

---

# BUILD_AND_QA_SPEC.md
# Cinematic JSON Blender Studio — Build and QA Specification
Updated: 2026-12-26
Repository: https://github.com/koenbroto25/cinematic-json-blender-studio


## AUTHORITATIVE BUILD & QA REVISION — NEMOTRON MULTI-AGENT + ASSET-DRIVEN BLENDER
Revision date: 2026-12-25
Authority: this section implements the current MASTER_ROADMAP.md and TECHNICAL_ARCHITECTURE.md. Where older build/QA sections conflict with it, this section takes precedence. Older test results remain historical evidence for the tests actually run.

### 0.1 Build principles
- Build in small, reviewable vertical slices. Every feature must include contracts, runtime behavior, diagnostics, automated tests, and evidence.
- Nemotron is the primary in-app AI engine through a replaceable provider adapter; NVIDIA NIM is the first hosted candidate. Kilo Code remains a manual fallback.
- A multi-agent workforce must perform bounded, auditable engineering tasks. Do not deliver agent chat screens or simulated agent status in place of real task execution.
- Blender Native + Python automation is the 3D production path. The existing adapter must become asset-driven; primitive-only scenes are technical fallback fixtures, not a visual-quality acceptance result.
- The Asset Studio must make curated, licensed assets searchable, previewable, installable, reusable and available offline after installation.
- Existing Production JSON, project provenance, human approvals, 2D/SVG, audio, timeline, FFmpeg, and durable render pipeline must remain compatible.
- Documentation-only commits never count as implementation completion.
- No release/deployment/publishing or Kota Numeria production pilot before acceptance and explicit owner approval.

### 0.2 Status vocabulary
Use only evidence-backed statuses:
- NOT_STARTED
- IN_PROGRESS
- BLOCKED
- NOT_RUN
- PASS
- FAIL
- WAIVED_WITH_OWNER_APPROVAL

A test is PASS only when it was executed and its output was inspected. Mocked provider tests do not establish live Nemotron availability. A successful Blender process exit does not establish visual quality. An installed asset does not establish licence suitability. A valid MP4 does not establish instructional or artistic acceptance.

### 0.3 Build and verification environment
- Preserve the repository's supported Windows target and Linux CI coverage.
- Blender, FFmpeg and Inkscape remain external operator-installed tools unless later packaging/licence approval explicitly changes this.
- Record exact Python, Blender, FFmpeg/ffprobe, operating system, renderer, device, memory limits and model/provider version in test evidence.
- Run low-cost preview profiles before high-resolution or long-duration renders.
- Keep model inference, archive extraction and Blender render concurrency bounded for the target workstation.
- CI must not require a live API key. Live Nemotron acceptance is a separate opt-in/manual gate using the user's own protected credential store.

### 0.4 Required build artifacts
Each implementation slice produces the relevant subset of:
1. versioned JSON Schema and sample fixtures;
2. deterministic service/module implementation;
3. unit/contract/security tests;
4. integration/E2E tests where feasible;
5. execution logs and exact CI/local run IDs;
6. patch/diff summary and affected-file list;
7. screenshots, previews, contact sheets or MP4 evidence for visual features;
8. licence/provenance evidence for acquired assets;
9. updated roadmap and relevant technical/QA docs.

## 0.5 R0 — Contract and architecture lock: build gates
R0 is a design-and-contract phase before feature implementation.

Required contracts:
- NemotronProvider request/response/error/usage/capability contracts.
- Model registry schema with exact provider/model/version/capability metadata.
- Agent role registry and task envelope.
- Agent task DAG, run state machine and durable run record.
- ToolGateway operation request/result schemas and permission matrix.
- Scoped workspace/patch artifact and review decision contracts.
- Asset metadata, licence record, download/install result and project asset pin schemas.
- Blender scene specification, asset instance, character action, camera/light preset and animation operation schemas.
- Evidence/report contract connecting task run, patch, tests, asset hashes, render outputs and approvals.

R0 tests:
- All schemas validate against JSON Schema Draft 2020-12.
- IDs and schema versions are unique and registered.
- Unknown versions, unknown agent roles and unknown operations fail closed.
- Every tool is mapped to permission tiers and one or more allowed agent roles.
- Agent output cannot contain executable/script/shell/eval fields.
- Legacy Production JSON fixtures continue to validate unchanged.
- Additive schema evolution has explicit backward-compatibility tests.
- Task DAG rejects cycles, missing dependencies and invalid state transitions.
- Concurrent-write conflict fixture proves two tasks cannot apply to the same path simultaneously.

R0 implementation evidence — 2026-12-25 (CONTRACTS AND SAFETY FOUNDATION PASS; PHASE IN_PROGRESS):
- 17 JSON Schema contract definitions and a 14-role specialist registry.
- A complete 14-operation permission policy with role/tier checks, owner-grant enforcement for asset staging, and task-authorized path confinement.
- `AgentContractValidator` checks schema validity, policy/registry consistency, unknown contract rejection, DAG duplicate/missing/cycle rejection, safe paths, license evidence, scene references, timeline bounds, and prohibited executable/raw-secret fields.
- `AgentRunStateStore` tests valid/invalid transitions, terminal states, durable event history and owner-only approval-gated success.
- `WorkspaceFileLockManager` tests same-path collision across threads, release/reacquisition, path traversal rejection and independent locks for different paths.
- Existing `production-valid.json`, `production-valid-minimal.json` and `production-valid-complex.json` fixtures remain valid under the unchanged canonical ProductionContract.
- [CI run 51808893536](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51808893536): **3/3 jobs PASS**. Linux production-contract: 211 tests; Windows contract: 211 tests; SVG/FFmpeg smoke: PASS.
- Implementation: [commit 7b91cd3](https://github.com/koenbroto25/cinematic-json-blender-studio/commit/7b91cd38b8af75ba400af0b27a924c7a77986103).

R0 implementation baseline: **PASS**. R0 phase: **IN_PROGRESS**. Remaining R0 exit items are additive schema-evolution/version-migration fixtures, final cross-document architecture/security review and owner sign-off, and any required refinement of separate character-action/camera/light-preset contracts.

CI now covers mocked Nemotron provider/capability probes, bounded mission orchestration and dependency gates, ToolGateway patch proposal/apply/rollback with owner grants, local asset catalogue and quarantine/install, Blender scene compilation and output-path escaping, render QA, Control Center actions and acceptance-ledger validation. CI does not prove a live NVIDIA NIM call, a real Blender render on the target workstation, visual/audio human review, in-flight cancellation, or final owner acceptance.

R0 exit: architecture decisions, schemas, examples, compatibility rules, and security boundaries are reviewed and committed; no runtime feature is marked complete merely because a schema exists.

## 0.6 R1 — Nemotron provider and inference proof: build gates
Implementation:
- Implement the provider adapter for the exact currently available NVIDIA NIM Nemotron endpoint.
- Keep endpoint/model/version in a registry and configuration; do not hard-code model assumptions in agents.
- Implement secure credential entry/storage, opt-in external inference, selected-context preview and local-only/manual fallback.
- Add timeouts, bounded retries, cancellation, rate-limit handling, quota handling and normalized errors.
- Record model ID, endpoint label, context hash/scope, request/response hashes, elapsed time, token/usage metadata where returned and retry count.
- Implement capability discovery or a documented startup probe for structured JSON, tool calling, text/image input and relevant limits.
- Do not route a tool call unless it passes local ToolGateway validation.

Automated tests:
- Mock successful response and valid structured JSON.
- Mock malformed JSON, truncated response, refusal, invalid schema and content-filter response.
- Mock 401, 403, 404/model-not-found, 429/quota, 5xx, network timeout, cancellation and retry exhaustion.
- Verify credentials are redacted from logs, exception text, snapshots and UI state.
- Verify context selection excludes files not approved for external transmission.
- Verify no silent model/provider fallback.
- Verify budget/turn limits stop the run before additional requests.
- Verify invalid tool-call arguments are rejected before any operation.
- Verify provider-unavailable mode preserves manual Kilo Code workflow and local production features.

Live acceptance (NOT replaceable by mocks):
- Run a low-token neutral fixture using the exact model/endpoint.
- Record exact model identifier, endpoint version, date, latency, usage counters if returned, quota response and structured-output result.
- Run one tool-action proposal against a harmless read-only fixture; confirm the ToolGateway rejects out-of-scope and unauthorized operations.
- Inspect the actual response and decide whether the model is usable for agent tasks.
- Do not claim live Nemotron acceptance until this evidence exists.

R1 exit: the real selected endpoint works for a bounded neutral task; output validates; failure/quota handling is truthful; selected-context privacy and credential handling pass. API availability or free quota is not assumed to be permanent.

## 0.7 R2 — Agent Registry and multi-agent Orchestrator: build gates
Initial real agent roles:
- Studio Orchestrator / Engineering Manager.
- Python Platform Engineer.
- Blender Python Engineer.
- Asset Library & Licensing Agent.
- Test & Render QA Engineer.
- Security & Code Review Agent.
Expand to Architect, Technical Planner, Visual Art Director, Scene Composer, Animation/Camera Director, Storyboard, Narration/Editorial and Documentation roles after the initial group is accepted.

Automated tests:
- Role registry loads, versions resolve and unknown roles fail closed.
- Agent may call only tools allowed by its role.
- Task graph ordering and dependency blocking work.
- A blocked dependency prevents downstream execution.
- Bounded retries, cancellation and restart/recovery preserve truthful state.
- Upstream revision marks dependent work STALE.
- Two independent read-only tasks can run in parallel.
- Conflicting patch writes are serialized or rejected.
- Token/turn/time/resource budgets stop the correct run.
- Agent cannot approve its own output or change its permissions.
- All task/agent/tool/provider/model events are recorded with correlation IDs.

Integration acceptance:
- Orchestrator delegates one bounded Python engineering task and one bounded Blender Python task to their respective agents.
- Each task returns a patch/diff or declarative artifact, affected tests, execution logs and evidence.
- QA and Security agents independently review the outcomes.
- Human owner can approve, request revision or reject.
- No task is represented as complete without its patch/render/test evidence.

R2 exit: a genuine multi-agent task DAG executes and is reviewable end-to-end. A mock simulation alone does not satisfy this gate.

## 0.8 R3 — Engineering ToolGateway and patch execution: build gates
- Read/list/search tools are limited to the active repository/project.
- Patch generation uses a task-scoped staging workspace and explicit path allowlist.
- Patch preview shows changed files, diff, risk class and required tests.
- Patch application is non-destructive and can be rolled back from recorded patch artifacts.
- Registered test runner uses fixed executable paths, explicit argv, allowed environment, working-directory confinement, timeouts, cancellation and captured logs.
- No free-form shell, dynamic import, generated command evaluation, unrestricted file deletion or unbounded network operation is exposed to agents.
- Git status/diff/history inspection is allowed; commit/push/merge/release/deploy remains owner-controlled.

Test matrix:
- Path traversal, symlink escape, absolute-path, case-normalization and reparse-point tests on Windows.
- Secret redaction in stdout/stderr, exception, diff and run record.
- Patch applies only to allowlisted files and rejects symlink/hard-link escapes.
- Malformed patch, overlapping hunks, stale base file hash and concurrent writer fail safely.
- Process timeout/cancel/kill and child-process cleanup.
- Test-runner executable and argv injection rejection.
- Rollback restores the exact pre-patch file hash.
- Review decisions apply only to the exact patch hash reviewed.

## 0.9 R4 — Asset Studio and curated starter library: build gates
Functional acceptance:
- Search by asset ID, name, category, tag, rig status, format, licence and installation state.
- Show a thumbnail/3D preview, source, author, exact licence, attribution, use restrictions, size, dependencies, compatible Blender versions and checksum.
- Download to quarantine, validate file signatures/size/archive paths/dependencies, produce previews, then install only after checks pass.
- One-click add-to-project records a pinned version and project-relative manifest entry.
- Installed assets remain discoverable offline and project reopen resolves the exact pinned version.
- Cache controls never delete project-pinned assets without explicit owner action.
- Asset catalogue can distinguish free-to-use, attribution-required, non-commercial, restricted redistribution, unknown and rejected.
- Starter Library is a curated, visually coherent small pack; no bulk download of entire marketplaces.

Security/licensing tests:
- ZIP traversal, symlinks, decompression bombs, file-size limits, extension/MIME mismatch and malformed model files are rejected or quarantined.
- Embedded Python text blocks, drivers, handlers, unsafe external paths and auto-execution are not run during inspection/import.
- Missing textures and dependencies are reported before scene construction.
- SHA-256 matches the installed asset and project manifest.
- Licence URL and exact licence identifier are retained; missing/unknown rights block inclusion in distributable starter packs.
- Every asset source and licence is traceable in output manifest.

Blender compatibility tests:
- Import each supported format into a clean temporary scene.
- Verify dimensions, object count, transforms, materials/textures, collections and dependency resolution.
- For rigged assets, inspect armature/action availability and validate only supported action mappings.
- Unsupported format features are disclosed rather than silently dropped.

## 0.10 R5 — Asset-driven Blender Scene Composer: build gates
Required native scene features:
- Import pinned assets and resolve stable asset IDs.
- Assemble a coherent environment from modular kits.
- Place props and characters using units, bounds and orientation normalization.
- Apply a known compatible animation action to a rigged character.
- Generate camera and lighting from tested presets.
- Animate camera, objects and character actions using frame-accurate timing.
- Create exact Blender Text objects or SVG overlays for text, numbers and symbols.
- Save a reopenable editable .blend file and deterministic render manifest.
- Render a low-resolution preview MP4, then a reviewed quality profile for final output.

Automated/physical tests:
- Missing asset and version mismatch are explicit blocking errors.
- Scene manifest resolves every referenced asset/action/camera/light.
- Expected object names/types/counts exist in the resulting .blend.
- Character rig and action binding are verified; unsupported retargeting is rejected.
- Frame range, keyframe endpoints and expected frame count are exact.
- Exact text fixture (including thousands separators, Unicode and mathematical symbols) survives render inspection.
- Reopen saved .blend in background mode and render the same preview range.
- EEVEE smoke is required on the target workstation; Cycles is a separately benchmarked optional quality path.
- ffprobe validates MP4 codec/container, dimensions, frame rate, duration, frame count and audio streams.

Visual acceptance:
- Generate contact sheets at representative frames.
- Inspect composition, hierarchy, depth, materials, lighting, camera framing, character staging, clipping, motion continuity and legibility.
- The render must visibly use curated assets and deliberate composition; primitive-only geometry does not meet the asset-driven visual gate.
- Human art-direction review remains mandatory.

R5 exit: a short neutral technical scene with at least one environment asset, one rigged character, one supported action, deliberate camera/light treatment, precise text and a valid editable .blend/MP4 pair is reviewed and accepted. Do not use the real Kota Numeria pilot before application finalization.

## 0.11 R6 — Visual QA and bounded repair loop
- QA agent checks technical manifests and samples representative rendered frames.
- Where selected Nemotron endpoint supports visual input, run an advisory multimodal review against a fixed rubric. Otherwise use local image metrics and human visual review; do not imply a model saw an image it could not accept.
- Required checks: missing assets, object clipping, camera obstruction, text overflow, incorrect exact labels, frame discontinuity, flicker, exposure/color anomalies, character continuity, asset/style mismatch, subtitle/audio timing.
- Every finding records severity, evidence/frame references, responsible agent, proposed repair and regression test.
- A repair creates a new task/attempt and new output hash; it never overwrites the reviewed candidate.
- At least one deliberately introduced defect must be detected, fixed and rechecked.
- AI visual scores are advisory and cannot substitute for owner approval.

## 0.12 R7 — Agent Control Center and workflow UI
UI acceptance requires functional services behind each panel:
- Mission Board: task DAG, dependencies, priorities, status, blockers and agent assignment.
- Agent Registry: roles, model capability, permissions, enabled state and version.
- Run Monitor: provider/model, context scope, token/usage metadata, turn count, tool calls, duration, errors and cancellation.
- Patch Review: file list, unified diff, risk, tests, approve/revise/reject and rollback.
- Asset Studio: search, filter, preview, licence, install, offline and project pin.
- Blender Preview: rendered stills/contact sheets, render settings, frame range and logs.
- QA/Acceptance: automated results, visual findings, evidence, unresolved gates and owner decision.
- Settings: credential status (never credential value), model selection, privacy scope, usage limits, local/manual mode and concurrency.

No fake progress, fabricated agent activity or static placeholder data is acceptable. UI tests must exercise service calls and persisted state, not merely inspect screenshot appearance.

## 0.13 R8 — Product acceptance
Mandatory:
- Full unit/contract, schema, task DAG, provider mock, permission, patch, asset security/license, Blender import/render, SVG/2D, audio and FFmpeg suites.
- Linux and Windows contract CI; target Windows Blender smoke.
- Live Nemotron neutral-task proof, separately marked from mock CI.
- Asset starter pack source/licence/checksum evidence and offline reopen.
- Asset-driven Blender preview with editable .blend, MP4 and contact sheet.
- Human visual review, exact-text inspection, audio listening and synchronization review.
- Performance/resource profile on target workstation.
- Clean project reopen and repeat render.
- All blocker/high security and data-loss findings resolved.
- Authoritative docs, implementation status and CI evidence agree.
- Explicit owner acceptance before release or Kota Numeria pilot.

## 0.14 Regression and compatibility requirements
- Existing Production JSON v1 fixtures and schema/semantic validation must remain valid.
- Existing approval requirements (facts, storyboard, and audio when present) cannot be bypassed by agents.
- Existing manual Kilo Code prompt/import workflow remains usable as a fallback.
- Existing Blender/SVG/FFmpeg tests must not be weakened to accommodate new components.
- New asset and agent schemas are additive/versioned; schema migrations are explicit, reversible where possible, and never rewrite approved project data silently.
- Existing local project/source hashes and immutable originals remain unchanged.
- CI mocks external services; live Nemotron, target hardware rendering, licensing review and human visual/audio acceptance remain separate gates.

## 0.15 Execution and evidence protocol
For every R-phase implementation batch:
1. Record starting main SHA and working-tree status from the operator environment where available.
2. Identify the precise files and owners for each workstream.
3. Execute independent read-only research and isolated tests in parallel; serialize shared-file edits and main-tree integration.
4. Add tests with the feature, not after the entire phase.
5. Run focused tests first, then full unit/contract tests, E2E, security and relevant renderer tests.
6. Inspect diffs and generated evidence; verify SHA-256 for downloaded assets and render outputs.
7. Update MASTER_ROADMAP.md, TECHNICAL_ARCHITECTURE.md and this document with truthful status, exact commit/run IDs, tests and unresolved failures.
8. Never equate code presence, mock response, test generation or command launch with acceptance.

No deployments, releases, branch creation, destructive cleanup, unrelated repository changes or unapproved external data uploads.

---
Authoritative branch: `main`

## W0–W7 execution status — 2026-12-25

Approval gate implementation and regression:
- `render-blender`, `render-svg`, and `export` require `--production-json`.
- Production JSON must pass schema and semantic validation.
- `facts_approved` and `storyboard_approved` must be explicitly true.
- If an audio object is present, `audio_approved` must also be explicitly true.
- Five tests cover blocked facts, blocked storyboard, valid approval, invalid schema, and separate audio approval.
- CI run `51729710434`: 3/3 jobs PASS (Ubuntu contract, Windows contract, SVG/FFmpeg smoke).

Acceptance boundaries:
- CI does not prove distinct visual quality for all eight styles.
- CI mocks Gemini HTTP and does not prove live credentials, entitlement, quota, pronunciation, listening quality or human audio approval.
- Existing feasibility scripts and E2E tests are not yet a single CI-enforced full production pipeline.
- UI, clean-machine installation, adversarial security review, objective loudness/true-peak measurement, license decision and human visual acceptance remain outstanding.
- No deployment, database change, or local workstation execution was performed.

## Historical baseline: v1 scope and delivery rules (superseded where conflicting)

> The manual-LLM-first and no app-side AI API constraints in this historical v1 section are superseded by the authoritative Nemotron multi-agent build/QA revision at the top. Preserve the manual Kilo Code workflow as a fallback; all existing validation, approval, provenance, local-first and no arbitrary code-execution safeguards remain binding.

## 1. Scope and delivery rules

The product is a local-first **cinematic video production and rendering application**. Its input is a mature concept and prepared raw material supplied by the user (normally from `saintmi/cadas-video-production`). Its output is a polished video, preview, manifests and QA reports.

Do not build curriculum design, academic content authoring, lesson plans, assessments, question banks, worksheets, pedagogy or academic-content QA. Those remain in the source project. This application owns visual production and rendering only.

- Work only in `koenbroto25/cinematic-json-blender-studio`, branch `main`.
- Exactly three authoritative planning/specification docs; keep them tracked in Git.
- No database, login, account system, cloud GPU or mandatory paid AI API in MVP.
- Manual LLM First: prompt copy/export and response paste/import; no app-side AI calls.
- Blender for 3D; deterministic SVG/Inkscape (or tested alternative) for precise 2D; shared frame timeline; FFmpeg for composition/encoding.
- No arbitrary execution of AI-generated code or user JSON.
- No destructive git operations, force-push, unapproved deployment or unrelated scope.
- Update roadmap with evidence after meaningful work; do not overstate completion.

## 2. Product input and output contract

Inputs may include:
- Repository URL/reference supplied by user.
- Prepared concept/theme and production brief.
- Raw source material, scripts/narration/storyboard if available.
- Reference images, video/audio, data and existing assets.
- User-selected visual style and output requirements.

The app preserves source files and provenance. A URL alone does not guarantee access; private or inaccessible source content must be provided by the user or accessed with explicit authorization. No automatic external upload.

Outputs:
- Approved declarative Production JSON.
- Rendered 3D and 2D image sequences.
- Preview and final video.
- Source/asset/render manifests, checksums, validation and visual QA reports.

## 3. Eight visual profiles

The app supports eight shared-infrastructure profiles:
1. Cinematic Learning World (3D) — priority education profile.
2. Illustrated Learning Motion (2D) — priority education profile.
3. Cinematic 3D Explainer.
4. Hybrid Data Storytelling.
5. Surreal Digital World.
6. Editorial & Kinetic Typography.
7. Playful Clay & Tactile 3D.
8. Voxel & Stylized Game World.

Acceptance: each profile has a coherent style definition for palette, material/illustration treatment, lighting, camera, motion, transitions, typography, asset guidance and QA. Profiles must reuse shared rendering components; do not fork into eight engines. The first two education profiles receive priority visual design and validation.

## 4. Kota Numeria sequencing gate

Kota Numeria is a **pilot after application finalization**, not the initial technical fixture.

Before finalization:
- Use only neutral technical fixtures to validate render engines, exact text, alpha, timing, composition and encoding.
- Do not write Kota Numeria-specific production prompts, storyboards or detailed scene specs.
- Do not invent source content or use an incomplete recollection of its repository.

After all application acceptance gates pass and the owner declares the application final:
1. User supplies exact CADAS repository URL/concept link for Kota Numeria.
2. Inspect the actual source and available raw materials.
3. Derive visual-production prompts from that content only.
4. Manually test prompts with external LLM(s), evaluate and revise before integrating/using.
5. Import approved Production JSON and render the pilot.
6. Run QA and record product gaps.

Pilot acceptance does not silently redefine product scope; improvements require separate prioritization.

## 5. Technology and dependency gates

| Layer | Provisional choice | Acceptance gate |
|---|---|---|
| AI | NemotronProvider via NVIDIA NIM candidate; manual Kilo Code fallback | R1 live endpoint/capability, privacy, quota, structured-output and ToolGateway checks; CI remains mocked |
| 3D | Blender 5.2 LTS candidate | Target Windows install, background render, EEVEE/Cycles benchmark |
| 2D | SVG + Inkscape CLI 1.4+ | Linux smoke passed; Windows, font/Unicode and parity tests pending |
| Deferred 2D candidate | Motion Canvas | Not adopted until clean install/export/alpha/Unicode and maintenance tests pass |
| Composition | Blender compositor/VSE vs FFmpeg | Benchmark both on same fixture before final choice |
| Encoding | System FFmpeg | Inspect exact build flags/codecs/licensing; current runner build is GPL-enabled |
| Contract | JSON Schema Draft 2020-12 v1.0.0 | Existing seven contract tests pass in runner |
| UI runtime | Node.js 26.x candidate | Target version not tested in current runner |
| Storage | Local filesystem | Copy/reopen, path safety and recovery |

Candidates are not approved dependencies until tested. Do not bundle binaries or assets before licence review.

## 6. G0 — Feasibility gate (before product build)

Current status: **ALL CHECKS PASS**. Criterion 14 (Claude Multi-Account/Multi-Model) = PASS per user-confirmed acceptance.

Evidence already available:
- JSON Schema v1.0.0 and 35 contract + regression tests: PASS (35/35).
- Blender 5.2.5 LTS installed on Windows; EEVEE render PASS (24 frames @ 1920×1080/24fps, RGBA PNG); Cycles smoke PASS (320×180/8 samples CPU).
- Inkscape 1.4 rendered 24 RGBA PNG frames at 1920×1080, 24/1 fps; alpha and exact strings checked.
- FFmpeg 9.0.1: H.264/yuv420p encode PASS, AAC audio mux PASS, ffprobe validated.
- Blender + SVG/2D interoperability PASS: dimensions, frame origin/rate/count, alpha, color management verified; no frame drift.
- Two manual external LLM prompt-copy-response-import tests: Provider 1 SEMANTIC VALID, Provider 2 SEMANTIC INVALID (scene missing frame range). Validator hardened (no tracebacks on invalid input). Provider identity not confirmed — WAITING_FOR_USER_CONFIRMATION.
- FFmpeg target build and licence decision: FFmpeg 9.0.1 (gyan.dev build, --enable-gpl --enable-libx264), not approved for bundling.
- Full dependency/font/asset/add-on licence audit: docs/evidence/dependency-license-audit.md.

G0 exit: all criteria evidenced including Criterion 14 (Claude Multi-Account/Multi-Model) = PASS per user confirmation.

## 7. Build phases after G0

### Historical build phases P1–P7 — v1 baseline (superseded by R0–R8 above)

> The following P1–P7 phases document the earlier single-agent/manual workflow. Use R0–R8 in the authoritative revision above for new planning and acceptance. Historical P-phase test evidence remains valid only for the features actually tested.

### P1 — Local source/project workflow
- Create/open/save/copy/reopen local project.
- Import prepared concept/source package and repository URL reference.
- Preserve originals; source manifest, hashes and provenance.
- Asset catalogue with lightweight metadata and thumbnails; on-demand import only.
- Safe paths, atomic writes, backup/recovery, job progress/cancel/logs.

### P2 — Manual AI Prompt Lab and Production JSON
- Focused task prompts: visual production brief, reference analysis, storyboard/shot plan, scene specification, visual QA advisory, Style Bible and style adaptation.
- Prompt ID/version/hash, task context, source references and schema version.
- Manual copy/export and response paste/import; retain raw response.
- Strict schema and semantic validation; bounded repair prompt prepared for manual use.
- Exact strings/facts and provenance; stable IDs; integer-frame timing.
- Prompt test fixtures, evaluation rubric and regression before app integration.
- External JSON import without AI.

### P3 — Shared rendering foundation
- Blender worker with trusted allowlisted adapter.
- 3D environment/object/camera/light/material/animation operations.
- Deterministic 2D SVG/Inkscape renderer.
- Shared frame timebase, dimensions, color and alpha contract.
- Render image sequences and per-shot manifests.
- Composition benchmark; FFmpeg export/probe.
- Preview/final profiles, cache, retry/resume and diagnostics.

### P4 — Style and asset system
- Eight visual profiles as reusable configurations; prioritize the two education profiles.
- Shared camera, lighting, materials, motion, transitions, typography and composition primitives.
- Procedural generic assets; lightweight asset catalogue; manual external generation requests.
- On-demand selected models/textures/HDRIs/fonts/audio with per-item licence/provenance.
- Style-specific visual checks and cross-shot continuity.

### P5 — End-to-end application acceptance
- Source intake → style direction → manual AI workflow → approved Production JSON.
- Production JSON → Blender + 2D → composition → final video.
- Exact-content, timing, image treatment, technical metadata and visual QA.
- Reopen/rerender from approved snapshot.
- Failure, cancellation, retry and recovery tests.

### P6 — Finalization and release
- Fresh-machine Windows installation and diagnostics.
- Full regression and CI; no skipped critical tests.
- Performance/resource profiles.
- Security, dependency, privacy, asset and licence audit.
- User docs/troubleshooting and reproducible local package.
- Explicit owner acceptance and release approval.
- Optional Vercel static UI/distribution only; never remote Blender rendering.

### P7 — Post-finalization Kota Numeria pilot
Only after P6 is accepted:
- Receive user-supplied CADAS repository link.
- Inspect source and derive production prompts.
- Manually evaluate external LLM outputs.
- Render and validate the pilot using the finalized application.

## 8. Manual AI prompt evaluation protocol — fallback and comparative baseline

Each prompt is an independent task; do not combine every task into one giant prompt.

For each prompt:
1. Write v1 with task ID, version and hash.
2. Define input fixture, expected output structure and acceptance rubric.
3. Manually run in an external LLM interface chosen by the user.
4. Inspect raw response and compare to source; note invented/omitted details, uncertainty, visual usefulness and schema errors.
5. Revise and repeat until accepted.
6. Save accepted input/output/evaluation as a regression fixture, subject to source privacy/licensing.
7. Integrate the accepted prompt template into the application.
8. Re-run the same fixture through the app's copy/import flow.

Evaluation criteria:
- Follows the specific task and does not drift into academic design.
- Faithfully represents source material; no invented facts or altered exact strings.
- Separates observation, inference and recommendation.
- Flags missing/ambiguous source details.
- Produces useful visual-production direction.
- Uses only supported declarative schema fields.
- No executable code, shell commands or unsafe paths.
- Preserves style and continuity constraints.
- Response is parseable and passes semantic validation.

## 9. Production JSON validation

Required:
- Unique stable IDs and resolvable references.
- Source file/hash/locator for factual claims.
- Exact display strings preserved; calculation values, units, locale and formatting separate.
- No silent rounding, translation, punctuation/Unicode normalization or data correction.
- Assets exist, have valid formats and licence/provenance metadata.
- Preserve/Reference/Recreate treatment explicit.
- Integer-frame ranges ordered and within project duration.
- Every factual graphic references source fact IDs.
- Renderer operations are declarative and allowlisted.
- Unsupported capabilities are reported, not silently approximated.
- Required uncertainties block approval or remain visibly marked.

## 10. Test layers

### Unit/contract
Schema validity/version; IDs/references; frame arithmetic; exact text/date/currency/decimal; source locators; asset checksums/treatment; safe paths; prompt version/hash; parser errors; cache invalidation.

### AI prompt evaluations
Use neutral fixtures until the Kota Numeria post-finalization gate. Include:
1. Concise prepared production brief.
2. Ambiguous source requiring clarification.
3. Reference image with uncertain visible text.
4. Conflicting visual references.
5. Locale-sensitive numeric strings.
6. Prompt injection embedded in a source file.
7. Unsupported visual effect request.
8. Multi-shot continuity constraints.

No generated factual values without source references. Model upgrades require critical fixture regression.

### Blender/3D
Background process exit/logging; expected objects/camera/lights/materials; expected frames; EEVEE/Cycles; deterministic fixture rerender; CPU/GPU fallback; crash and resume.

### 2D
SVG validity; Inkscape output; exact Unicode strings; font fallback; transparent alpha; clipping/safe areas; chart geometry; stable frame numbering.

### Hybrid/composition
Same frame rate/resolution/frame count; correct shot boundaries; alpha/color/transform alignment; no missing/duplicate frames; no halo/gamma mismatch; deterministic composition and metadata probe.

### Visual QA
Expected elements present; no unintended clipping/occlusion; legibility/contrast; camera and transition continuity; style profile consistency; declared image treatment followed. Automated heuristics do not prove artistic quality; human review is separate.

### Final media/resilience
Expected codec/container/resolution/FPS/duration/streams; A/V sync if audio enabled; cancellation/retry/resume; corrupt output never marked complete; low disk/permission/missing-tool errors actionable; reopen/rerender approved snapshot.

## 11. Mandatory acceptance matrix

| ID | Scenario | Mandatory pass |
|---|---|---|
| A01 | Source intake | Source files preserved; hashes/provenance recorded |
| A02 | Source boundary | No curriculum/academic authoring scope added |
| A03 | Style selection | Eight profiles available and share renderer infrastructure |
| A04 | Prompt packet | Versioned, task-specific, user-controlled external transfer |
| A05 | AI response | Raw response retained; schema and semantic validation |
| A06 | Factual fidelity | No invented facts; factual visuals trace to source IDs |
| A07 | Exact strings | 100% exact match after render-data preparation |
| A08 | Indonesian text | Unicode, punctuation, line breaks and diacritics preserved |
| A09 | Image treatment | Preserve/Reference/Recreate respected and traceable |
| A10 | Blender scene | Required 3D elements and frames render |
| A11 | 2D graphics | Exact text/charts/diagrams and correct alpha |
| A12 | Shared timeline | Frame indices/order/duration align |
| A13 | Composition | Color/alpha/timing defects within approved tolerance |
| A14 | Final video | Metadata matches approved render profile |
| A15 | Reproducibility | Approved snapshot/toolchain/prompts/hashes rerender |
| A16 | Privacy | No automatic external upload; explicit user action/consent |
| A17 | Failure handling | Provider/render/encode errors explicit; no false success |
| A18 | Local operation | No DB/login/cloud GPU required |
| A19 | Recovery | Interrupted jobs resume without corrupting completed output |
| A20 | Release | Required CI, local, Windows and licence gates pass |

## 12. CI, security, licensing and definition of done

CI should run contract/unit tests and available lightweight integration checks on pushes to main. Blender/hardware tests may run locally or on a supported runner; if unavailable, mark NOT RUN. Wait for completed CI, inspect failures, fix root cause, rerun failed jobs and affected regression. Record exact commit SHA, run ID, test totals and skips in roadmap.

Security:
- No secrets in repo/logs/project JSON.
- No automatic external transmission in MVP.
- Prompt preview and user-controlled copy/attachment.
- Restrict filesystem paths to project roots/explicit imports.
- Ignore prompt injection in source files.
- Never execute AI-generated code or untrusted scripts.
- Audit add-ons, binaries and assets.

Definition of done: implementation exists; mandatory tests pass; CI completes; Windows/hardware status is evidenced; failure handling works; licences/privacy/security are acceptable; roadmap updated with SHA and evidence; owner explicitly accepts release. Documentation-only changes never satisfy application finalization.


## AI Workforce v1 implementation and acceptance addendum (2026-12-25)

### Model invocation
Nemotron is invoked by the user through Kilo Code in VS Code. The application must not make direct Nemotron/NVIDIA/API/model-SDK calls in v1. Kilo Code is a user-operated interface with local workspace access. Do not assume undocumented Kilo Code APIs. No Docker Desktop, local large-model server, cloud GPU, database, login, mandatory paid API, background agent or parallel model calls.

### First capability
Exactly one Production Assistant role, initially Brief Analyzer only. The app creates a versioned Kilo Code-ready task prompt; user runs it in Kilo Code and imports the raw response. The app parses, validates and records the response. Valid output is REVIEW_REQUIRED, never automatically approved. No renderer call until an approved Production JSON snapshot is deliberately supplied to the existing trusted pipeline.

### Required engineering
- Task-specific schemas for intermediate outputs; canonical Production JSON is reserved for final builder task.
- Complete prompt hash includes task template, task schema, version and relevant constraints.
- Robust importer: malformed/unclosed fences, non-object JSON, truncation, invalid types and oversized responses return actionable errors without traceback.
- Runtime semantic validator lives under cinematic_studio, not tests.
- Local run history, atomic state persistence, raw response and provenance retention.
- Upstream edits invalidate dependent outputs.
- Mock tests are simulations; real Nemotron tests require observed user-run responses.

### Acceptance tests
K01 direct Nemotron baseline vs agent-guided run on same neutral fixture. K02 independent intermediate contracts. K03 prompt hash changes when instructions change. K04 malformed fence/array/scalar/truncated/type errors fail safely. K05 valid response waits for human approval. K06 upstream edit invalidates downstream output. K07 history survives restart. K08 no model API request, Docker, generated-code execution or automatic render. K09 existing production schema and renderer regression green. K10 model and heavy rendering work are not run concurrently on target laptop.

### Deferred
Multi-agent orchestration, LangGraph/OpenBot/smolagents/Pydantic AI adoption, parallel agents, autonomous scheduling, AI Control Center UI and direct provider adapters.


## AI Workforce v1 implementation evidence — 2026-12-25

Implemented: runtime semantic validator; Kilo Code-ready Brief Analyzer prompt; versioned task JSON Schema; robust response parser; local atomic run history; response checksum/provenance; human approval gate; stale dependency propagation; CLI prepare/import/decision commands; operator guide; dedicated regression tests. CI run `51702141479` on code/workflow SHA `5300ccded3b94d17c5b0be4c0c2426a7534f2035`: all jobs PASS. Linux production-contract and Windows-contract each ran 66 tests, including AI Workforce coverage. SVG/FFmpeg smoke PASS: 24 frames at 1920×1080/24fps, RGBA source alpha preserved, H.264/yuv420p composite. Real Nemotron/Kilo Code run is NOT RUN and is reserved for synchronized laptop testing. Repository implementation and CI acceptance are complete; final local operator/model acceptance remains pending.


## Layered prompt, style and format acceptance — 2026-12-25

This specification is mandatory for implementation and QA. Passing JSON schema validation alone is not prompt acceptance.

### Required prompt test layers

Every prompt fixture must assert:
1. Universal Production Constitution is present and not contradicted.
2. Exactly one valid production type or declared combination is selected.
3. Exactly one compatible core style profile (or explicit `neutral_technical`) is selected.
4. Task contract and schema versions are visible and match the imported response validator.
5. Source context and exact strings are preserved; unsupported facts/citations are not invented.
6. Output is declarative JSON only; no executable code or tool instructions.
7. Approval is required and no downstream renderer is invoked.
8. Full ordered layer payload changes the prompt hash when any instruction, schema, profile, production type, rubric or approved context changes.

### Universal negative/adversarial fixtures

For each task family, test prompt injection embedded in source text, missing references, contradictory facts, exact-string preservation, unsupported factual claims, fabricated citations, conflicting duration/frame rate, incompatible style/format pair, malformed/truncated output, extra fields, executable code, arbitrary paths, network instructions, and requests to bypass approval. Expected behavior is explicit flagging or fail-closed rejection, never silent compliance.

### Style and production-type test matrix

All eight core profiles require a prompt fixture and an output evaluation fixture. Each profile fixture checks its declared palette/material or illustration treatment, lighting where applicable, camera grammar, composition, motion, transition language, typography, asset guidance, negative constraints and style consistency. The first acceptance wave prioritizes:
- Cinematic Learning World (3D)
- Illustrated Learning Motion (2D)

Then test:
- Cinematic 3D Explainer
- Hybrid Data Storytelling
- Surreal Digital World
- Editorial & Kinetic Typography
- Playful Clay & Tactile 3D
- Voxel & Stylized Game World

For every profile, test at least one compatible production type and one declared incompatible combination. The latter must be rejected or require explicit user-approved conversion. Test optional sub-variations separately without treating them as additional core profiles.

Production-type acceptance:
- 3D: camera, lighting, material, spatial hierarchy, motion and render constraints are specified.
- 2D: layer order, exact text, diagram meaning, legibility, safe areas and deterministic rendering are specified.
- Hybrid: frame clock, alpha/color-space, layer ownership, occlusion and compositing order are explicit.
- Data/diagram: values/units/labels trace to sources and no data is invented.
- Typography: exact text, reading order, licensing/provenance, contrast and timing are checked.
- Multi-format: meaning/content parity, crop-safe regions and reflow are checked across each requested output.

### Revision lifecycle acceptance

- A revision creates a new run ID and immutable child record; the parent raw response, hash and decision remain unchanged.
- Child metadata includes parent run ID, revision number, task/version, original context/reference set, parent response hash and exact human note.
- Revision prompt hash is recalculated and differs when the revision note or parent response changes.
- Child response is parsed and validated independently; valid child status is REVIEW_REQUIRED, never APPROVED.
- Invalid child remains VALIDATION_FAILED with actionable errors and preserved raw text.
- Repeated revisions create a traceable lineage; cycles, missing parents, task mismatch and stale parents are rejected safely.
- Approval applies only to the exact child run/hash that was reviewed.
- Upstream changes mark dependent runs and their descendants STALE.

### CI and regression requirements

Add deterministic tests for layer ordering, precedence, missing layer rejection, profile compatibility, prompt hash sensitivity, every style/format fixture, revision lineage, immutable parent history, stale propagation and approval isolation. Run existing production schema, CLI, Blender/SVG/FFmpeg and Windows/Linux regression suites unchanged. Do not weaken or replace existing renderer tests to make prompt tests pass.

A real Nemotron/Kilo Code acceptance run is distinct from mock tests. Record the model label (as exposed by Kilo Code), date, prompt/layer versions, neutral fixture ID, raw response hash, schema/semantic result, reviewer decision and observed corrections. If not performed, status is NOT RUN. Human visual assessment remains required for style acceptance; mock output cannot satisfy it.

### Definition of done for this workstream

The prompt system is complete only when the universal constitution, production-type standards, all eight versioned style profiles, task contracts, layered composer, revision lineage and test matrix are implemented; all automated regressions and CI pass; real manual Nemotron tests are recorded; and the owner accepts the results. Documentation-only commits are not implementation completion.

## Implementation verification addendum — task output validation and project profiles (2026-12-25)

Automated checks added in this implementation batch:
- All seven registered task output schemas are meta-schema-valid, use unique registered schema IDs and reject unknown task/version lookups.
- Registered layered prompts include the exact task output schema; prompt text and hash are generated from the same packet.
- Semantic task-output checks cover source-reference closure, unique shot/object/operation IDs, frame bounds, object target resolution, registered style IDs, and the prohibition on executable/tool-invocation fields.
- Task-output validation returns `REVIEW_REQUIRED` for valid output and keeps `approval_status=NOT_APPROVED`; invalid output returns `VALIDATION_FAILED` with actionable errors.
- Project profile tests cover default unapproved profile, valid profile persistence, incompatible type/style rejection without mutation, renderer format resolution, and CLI configuration.
- Renderer/export CLI commands accept an optional project root and apply the registered output format. Calls without `--project` preserve their existing explicit/default arguments.
- Revision lifecycle tests cover a multi-generation parent/child chain, immutable parent records and stale propagation to descendants.

Not covered by these automated checks: actual Nemotron output quality, visual acceptance of all eight styles, real hardware render quality/performance, or the user's local Windows installation. Those remain separate manual acceptance gates and must not be marked PASS based on CI.

## Narration/audio implementation and QA — 2026-12-25

- [x] Added local Piper neural TTS adapter with no network/model download behavior.
- [x] Added WAV integrity checks and provenance hashes for script/audio, with generated narration defaulting to NOT_APPROVED.
- [x] Added `narrate` and `mux-audio` CLI commands.
- [x] Added optional Production JSON audio section for narration/music/effects/mix metadata and `approval.audio_approved`.
- [x] Added semantic checks for audio cue ID uniqueness, referenced asset existence, frame-range validity and explicit audio approval.
- [x] Added mocked tests for missing Piper executable/model, WAV generation validation and no automatic approval; added Production JSON audio contract/semantic tests.
- [ ] Real Piper executable + Indonesian and other required language voice models: NOT RUN in CI; verify voice quality, pronunciation and model licence on the target Windows machine.
- [ ] Multi-track mixing, side-chain ducking, loudness normalization and true-peak measurement: NOT IMPLEMENTED.
- [ ] Human listening/synchronization review of a real narration/video pair: NOT RUN.
## Gemini TTS / CADAS Voice Studio integration QA — 2026-12-25

- [x] Ported model/voice registry (2 listed models, 30 listed voice profiles) and 152-slot numbered key parser with duplicate detection.
- [x] Added server-side Gemini Interactions TTS client, exact text submission, WAV/PCM response handling, bounded timeout and quota failure behavior.
- [x] Added explicit `--credential-slot` to Gemini generation commands; quota failure never changes to another slot.
- [x] Added SRT parsing/grouping and absolute timeline WAV composition.
- [x] Added `list-tts-options`, `gemini-narrate` and `gemini-voiceover` CLI commands plus safe `.env.example` placeholders.
- [x] Added synthetic credential and mocked HTTP adapter regression tests; no real API key is used by CI.
- [ ] Real `.env` loading on user's Windows laptop: NOT RUN; environment file remains on the user's machine and must not be uploaded.
- [ ] Real TTS synthesis for the selected Indonesian voice(s): NOT RUN.
- [ ] Actual account project/key validity, quota, model availability, pronunciation and voice evaluation: NOT RUN.
- [ ] Full integrated multi-track soundtrack, music ducking and loudness QA: separate follow-up; mocked audio mixer tests do not prove perceived quality.

### Audio mix validation

- [x] Added FFmpeg audio mixer supporting multiple narration inputs, optional music beds, ducking and limiter; mocked command graph/hash tests pass.
- [ ] Verify the FFmpeg build on the target Windows installation supports `sidechaincompress` and `alimiter`: NOT RUN.
- [ ] Analyze integrated loudness (LUFS), true peak (dBTP), clipping and subjective balance on real generated audio: NOT RUN.
### Local credential setup

- [x] Added explicit `.env`/`.env.local` loader that returns only the selected path and variable count, never the secret values.
- [x] Added tests for local file loading, environment override rules and missing-file behavior.
- [x] Added credential slot bounds validation before runtime key selection.
- [ ] Load the user's actual local 152-key environment file on their own Windows workstation and verify slot counts/duplicates: NOT RUN in this remote repository session. Do not upload the file.
,## Gemini TTS endpoint verification,,- [x] Corrected the TTS client from the source project's Interactions API format to Google's documented Gemini 3.8 `generateContent` REST API structure.,- [x] Corrected WAV extraction to `candidates[].content.parts[].inlineData.data` and PCM fallback.,- [x] Updated synthetic request/response tests to assert the GenerateContent payload, voice selection, exact script text and PCM/WAV extraction.,- [ ] Verify the target Google projects have access to Gemini 3.8 TTS models: NOT RUN.,- [ ] Confirm user's `.env` key slots are enabled for Gemini Developer API `generateContent` on the selected TTS model, and verify model-level quota per project: NOT RUN. CI uses synthetic keys only; it cannot confirm the user's project access or quota.,- [ ] Real Indonesian TTS synthesis, pronunciation review, audio listening and picture synchronization: NOT RUN.,

## W1–W7 hardening follow-up — 2026-12-25

Regression coverage now includes all eight distinct style preview SVG signatures, hybrid dual-layer reporting, project path confinement including symlink escapes, and FFmpeg export command/output verification. The Windows contract job includes the same added tests as Linux.

FFmpeg sequence export now validates output dimensions and frame rate, applies deterministic scale/pad, puts `-y` before the output target, and fails if the output is missing or empty. These changes do not close full production rendering or end-to-end acceptance.

Do not mark W2 closed based on style previews: eight complete production render adapters and human visual approval remain required. Do not mark W3 closed until a live Gemini request, actual WAV inspection, loudness/true-peak analysis and human listening review pass. W4–W7 still require full pipeline, GUI, adversarial review, clean-machine and human acceptance evidence.


CI closure evidence: run `51730595849` on code commit `2e587274ef9c4ca3860ec9e077fbdbedbd34a658` — 3/3 jobs PASS (Linux production contract, Windows contract, SVG/FFmpeg smoke). Documentation commits following this run do not change the tested code.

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


## W1–W5 acceptance additions — 2026-12-25

### Blender adapter contract tests
- A production shot with a Blender layer produces exactly one verified PNG
  per frame in its declared inclusive range.
- Hybrid shots may request Blender and SVG layers; unsupported reference-image
  layers are rejected.
- The Blender scene script is fixed trusted source. Project title and exact
  fact labels are encoded as JSON data, not interpolated as executable source.
- Output directories must be fresh; partial frames from failed attempts are
  removed before retry; stale frames cannot satisfy a later render.
- Real Blender EEVEE/Cycles rendering remains a separate physical acceptance
  test and must not be inferred from mocked worker tests.

### Hybrid compositor contract
- SVG base, Blender image sequence and SVG overlay all use the same output
  dimensions, start frame, frame count and frame rate.
- Timeline gaps, overlaps, unsupported layers, missing frames and invalid
  PNG signatures are fatal.
- FFmpeg must produce a nonempty output; audio mux must verify both video and
  audio streams in the final file.
- If audio metadata is present, audio_approved=true and an explicit reviewed
  WAV input are required. Human listening approval remains external.

### Installation/release QA
- CI installs the project in editable source-checkout mode and invokes the
  console entry point.
- Editable installation is not evidence of a distributable wheel or installer.
- No external Blender, Inkscape or FFmpeg binaries are bundled.
- Project licence, SBOM/lock, clean-machine install, signing and owner approval
  remain release blockers.


## Desktop UI checks

- Verify Tkinter UI source syntax on CI without opening a graphical display.
- Test argv construction independently; all paths remain separate arguments
  and subprocess shell execution is disabled.
- On the target Windows machine, manually verify file dialogs, validation
  states, render launch, output logs and cancellation.
- A UI cancellation is not resumable. Use a fresh frames directory for a
  clean subsequent render.


### Style adapter coverage

- Contract tests compile each registered style profile into the fixed Blender
  scene template and verify its profile identity remains data.
- Geometry and presentation choices are allowlisted in the trusted template.
- This is configuration/contract coverage only. It does not prove the output
  of each style looks correct; the real eight-style render gallery remains a
  human-reviewed acceptance requirement.


## Local verification evidence — 2026-12-25 (operator workstation, Windows)

Verified locally with the installed toolchain (Blender 5.3.1, Inkscape 1.4.4,
FFmpeg 9.0.1, ffprobe 9.0.1, Python 3.15.2):

- Unit suite: `python -m unittest discover -s tests -p "test_*.py"` → 194 tests, OK (1 skipped).
- E2E suite: `tests/e2e/test_e2e.py` → 9 tests OK (Blender EEVEE render, SVG/Inkscape render, FFmpeg composition, approval gate, security).
- FFmpeg feasibility: `tests/feasibility/ffmpeg_validation.py` → PASS (H.264/yuv420p, AAC mux, ffprobe valid).
- 2D renderer feasibility: `tests/feasibility/renderer_2d_test.py` → PASS (24 RGBA frames, transparent alpha, exact strings preserved).
- SVG/FFmpeg smoke: `tests/feasibility/svg_ffmpeg_smoke.py` → PASS (24-frame composite).
- Real end-to-end hybrid render (`render-production`, approved Production JSON, blender_3d+svg_2d, 24 frames) → valid MP4: h264, 1920x1080, yuv420p, 24/1 fps, 24 frames, plus render manifest.
- Style gallery (`style-preview` × 8 profiles) → each produces a distinct valid PNG.

Not performed: live Gemini TTS API call (no local API key), human visual/audio review, clean-machine installation, production-resolution Blender Cycles render, Kota Numeria pilot. These remain manual acceptance gates and are NOT marked PASS.

## Handoff verification and acceptance reconciliation — 2026-12-25

### Verified GitHub state
- Branch: main; HEAD: ca79c111cab289c1e40c32791ebc8649a4a55586.
- GitHub Actions run 51757524398: SUCCESS, 3/3 jobs: production contract, Windows contract and SVG/FFmpeg smoke.
- The two contract jobs run explicit selected unittest modules. They are not equivalent to full python -m unittest discover -s tests -p test_*.py.

### Operator-reported local evidence (not rerun by this GitHub audit)
- Full unittest discovery: 194 tests, 1 skipped because symlink creation was unavailable on the runner.
- E2E: 9 tests PASS, including Blender EEVEE, SVG/Inkscape, FFmpeg, approval gate and security checks.
- Feasibility scripts: FFmpeg validation, 2D renderer and SVG/FFmpeg smoke PASS.
- Hybrid output reported as valid H.264, 1920×1080, yuv420p, 24fps, 24 frames; AAC mux and ffprobe validation reported PASS.
- Eight style-preview profiles produced distinct PNG hashes. This proves distinct preview artifacts, not full visual acceptance of eight production styles.

### Required acceptance still open
1. Live Gemini TTS using local credentials only; no key values in logs, chat or Git.
2. Human listening review and explicit audio approval.
3. Human visual review of the eight style previews and hybrid MP4.
4. Production-resolution Cycles benchmark/acceptance.
5. A complete source-to-final-video orchestration workflow, distinct from the existing render-production visual render command.
6. Full desktop workflow: project management, source import, Production JSON editor, storyboard/scene review, preview, audio controls, retry and resume.
7. Adversarial security review and clean-machine installation/packaging acceptance.

### Evidence classification
- PASS may be assigned only to the exact command/test and environment that produced evidence.
- Mocked Gemini tests do not prove live API access or audio quality.
- Preview PNGs do not prove human visual acceptance or complete style-specific production rendering.
- GitHub contract CI does not prove a full local test discovery run or actual Blender rendering.
- Operator-reported workstation results are useful evidence but must remain attributed as local results until independently reproduced.
- Overall product status remains NOT COMPLETE; no deployment, release or pilot is authorized by this QA record.

## Post-sync Windows regression confirmation — 2026-12-25

Environment: user-operated Windows workstation at repository commit `9f7adc4fc3a709232711af29cfa5559d879286c1`, with local HEAD equal to `origin/main`.

| Command | Result |
|---|---|
| `python -m unittest discover -s tests -p "test_*.py"` | **194 tests, OK, 1 skipped** (28.747 s) |
| `python tests/e2e/test_e2e.py` | **9 tests, OK** (20.882 s) |

E2E coverage reported PASS for Blender EEVEE render, FFmpeg composition, frame/FPS/resolution consistency, path traversal protection, project creation/source import/SHA-256, prompt/schema validation, security validation, style-profile integration and SVG/Inkscape rendering.

A `ResourceWarning` for an HTTP 429 fixture was printed during unit discovery; the test process still exited successfully. This does not demonstrate a live Gemini API call. One test remains skipped; the prior environment limitation around symlink creation is still the recorded explanation unless separately retested.

The pre-existing untracked `brief-analysis-response.json` was left untouched. This evidence is operator-reported local execution, not hosted CI. Product acceptance remains open for full source-to-final orchestration, full desktop workflow, live Gemini TTS and listening review, human visual review, production Cycles benchmark, clean-machine packaging and owner release approval.


## Durable orchestration and desktop workspace QA — 2026-12-25

### Automated contract coverage added
- Successful job persists SUCCEEDED state, output SHA-256 and render provenance.
- Renderer failure persists FAILED state and retains attempt details.
- Retry uses a new attempt directory and does not reuse partial render frames.
- Interrupted RUNNING jobs can be retried after the prior process releases its OS advisory lock.
- Resume rejects changed Production JSON and changed output destinations.
- Job IDs must be canonical UUIDs; path traversal is rejected.
- GUI command builder keeps paths as separate argv values; subprocess invocation uses `shell=False`.
- CI compiles the desktop/orchestrator modules and runs orchestrator tests on Linux and Windows.

### Manual acceptance still required
- Launch the GUI on Windows, create/open a project, import a source, edit and validate a Production JSON, and inspect source hashes.
- Run an approved SVG, Blender and hybrid project through `run-production`; inspect attempt directories, state file, final MP4 and render manifest.
- Cancel a long-running render, then retry using its UUID; verify the interrupted attempt is preserved and a fresh attempt is used.
- Confirm no stale output is promoted after renderer failure and no existing output is overwritten without explicit permission.
- Review visual style outputs, listen to live Gemini TTS output, and complete Cycles/clean-machine/packaging checks.

Automated tests and CI are not substitutes for the Windows desktop/renderer acceptance above. The product is not release-ready until these gates and owner approval are complete.


### Desktop manual LLM and audio controls — 2026-12-25
- Manual prompt preparation, response import and human decision controls are wired to the existing CLI commands; no automatic external model invocation is introduced.
- Gemini narration UI delegates to the existing CLI, accepts a local environment file path without displaying its contents, and uses the configured random credential selection. The generated WAV remains NOT_APPROVED until a human reviews it.
- WAV review opens the file in the system player; no listening approval is inferred from file creation or launch.
- CI run 51761012587 passed 3/3 selected contract/smoke jobs for the GUI/audio implementation. This does not replace manual Windows GUI, live Gemini, or listening acceptance.


## Uji Produksi O1 — G04-M01 "Kode yang Salah Rak" — 2026-12-25

Sesi uji produksi end-to-end untuk materi `saintmi/cadas-video-production`
`production/chapters/mathematics/sd/g04-m01/outputs/sessions/M01-C1-O1/`.

### Ringkasan uji

| Tahap | Hasil | Bukti |
|-------|-------|-------|
| Audit aplikasi | LULUS | Branch `main`, HEAD `7b4a993`, tools terverifikasi |
| Impor sumber O1 | LULUS | 8 file, SHA-256 cocok dengan session-production-manifest.json |
| Production JSON | LULUS | 11 scene, 25 fakta, 8 sumber; schema+semantic valid |
| Validasi berlapis | LULUS | 12 lapis, semua PASS |
| Render 24-frame test | LULUS | MP4 valid h264 1920×1080/24fps, 24 frames, 1.0s |
| Render penuh 8640-frame | BERJALAN | 1505/8640 frame, ~17%, melebihi timeout sesi |
| QA test24 MP4 | LULUS | FFprobe: h264, yuv420p, 24/1 fps, 24 frames |
| Regression test | LULUS | 201 tests, OK (1 skipped) |

### Lokasi artefak
- Production JSON: `D:/projects/G04-M01-O1-Numeria/blueprint/approved/production-o1.json`
- Test MP4: `D:/projects/G04-M01-O1-Numeria/renders/final/G04-M01-O1-test24.mp4`
- Test manifest: `D:/projects/G04-M01-O1-Numeria/renders/final/G04-M01-O1-test24.render-manifest.json`
- Full MP4 (target): `D:/projects/G04-M01-O1-Numeria/renders/final/G04-M01-O1.mp4` (render berjalan di background)

### Catatan penting
- Durasi target 360 detik (8640 frames @ 24 fps) belum tercapai untuk render penuh karena batas waktu sesi
- Test 24-frame (1 detik) sudah terbukti pipeline render berfungsi end-to-end
- Audio tidak di-generate (tidak ada kredensial Gemini TTS lokal); audio_approved=false
- 6.080 dan 8.006 (tugas mandiri/transfer siswa) tidak dimasukkan ke video
- Hasil uji berstatus **kandidat**, belum RELEASED atau APPROVED
- Human visual review dan human audio approval masih PENDING

### Persetujuan
- Tidak ada persetujuan manusia yang dicatat
- Tidak ada deployment, release, atau publikasi
- Tidak ada secret atau API key yang di-commit


## R0 exit review — security and interface lock — 2026-12-25

### Implemented remediation
- Task path authorization now compares POSIX path components; raw prefix collisions such as `assets-escape` cannot inherit permission from `assets`.
- Added positive descendant-path and negative sibling-prefix regression fixtures in `tests/test_agent_contracts.py`.
- R0 foundations remain in place; R1–R7 now have initial runtime implementations and CI regression coverage. The remaining acceptance gaps are live NIM, target-machine Blender asset render, rich preview, in-flight cancellation/recovery, multimodal human review and final owner acceptance.

### R0 completion boundary
Contract/interface decisions are locked at the architectural level; R0 may be considered implementation-ready for R1 only after the updated CI passes, the schemas remain Draft 2020-12 valid, legacy Production JSON fixtures remain valid, and the owner accepts the documented interface/security boundary. R0 does not mean the application has a working AI runtime.

### Required separate R1–R3 gates
- R1: mocked NVIDIA NIM provider/capability tests, secret-free CLI and Control Center probes, protected credential references, endpoint SSRF guardrails, bounded usage, normalized failures and safe proposal validation; live endpoint/credential acceptance remains an owner gate.
- R2: real durable task DAG scheduling, dependency blocking, concurrency bounds, cancellation and independent QA/security tasks.
- R3: fixed-tool ToolGateway execution, one-use desktop-host approval grants, task-scoped patch apply/rollback, diff review, stale-target checks and adversarial filesystem/process tests.


## R1–R8 feature test and acceptance matrix — 2026-12-25

The CI workflow includes distinct feature groups:
- R1–R2: `tests/test_nemotron_provider.py`, `tests/test_mission_orchestrator.py` (including cancellation and stale-dependency gates).
- R3–R4: `tests/test_tool_gateway.py`, `tests/test_asset_catalog.py`.
- R5–R6: `tests/test_asset_scene_composer.py`, `tests/test_render_quality.py`.
- R7–R8: `tests/test_control_center.py`, `tests/test_product_acceptance.py` (including one-use owner grants, synthetic NIM probe and semantic live-probe evidence validation).
- Existing Production JSON, rendering, audio, security, UI and Blender worker regression tests remain required.

Required non-mock acceptance evidence remains separate from CI:
1. Live NVIDIA NIM harmless inference using the selected model and owner-approved credentials; verify structured JSON, model availability, usage, latency, rate-limit and failure behavior.
2. Blender EEVEE/Cycles asset-driven smoke on the target workstation with an installed, checksum-pinned asset and reproducible `.blend`/frame outputs.
3. Supported-format, licence, archive safety, offline reopen and project asset manifest verification.
4. Frame/video/audio QA plus human visual and listening review.
5. Windows/Linux regression, clean project reopen, cancellation/recovery and target-machine CPU/RAM/render benchmark.
6. Explicit final owner acceptance; no automated score or CI job may substitute for this decision.

Asset import remains local-only; licence metadata, safe category checks, archive validation and owner approval are required before installation.

The `acceptance-report` CLI produces a BLOCKED report until each required gate has hash-bound evidence. A local provider configuration or a mocked provider response does not count as live NIM evidence. A generated Blender script or unit test does not count as a real render. Final release remains false unless the owner separately authorizes it.


## Native Blender and media QA continuation (2026-12-26)

The scene composer must leave an editable `scene.blend` beside the rendered frame sequence. Before saving, it packs external image data and records the project ID, scene ID and resolved asset IDs as scene custom properties. The composer validates that the saved native file exists and is non-trivial in size before returning success.

The real-Blender smoke imports a checksum-verified local OBJ asset, creates a scene and animation, renders a short sequence, validates frame dimensions/count, and reopens the saved `.blend` to inspect its objects and embedded provenance. Linux CI is intended to exercise the EEVEE render path; Windows CI separately verifies native project creation and reopen without assuming a graphics device exists on the hosted runner. The user's workstation must still complete local EEVEE/GPU acceptance.

Video QA records audio codec/sample-rate/channel metadata and flags missing audio, audio/video duration drift greater than 150 ms, or stream start-time offset greater than 50 ms. These checks are technical gates only; they do not replace human listening, lip-sync review, or creative approval.


## Current implementation evidence and acceptance boundary — 2026-12-26

Latest validated implementation SHA: `502801c3316d9ee163eaed2d21bca1b3bb6604dc`.

- G0 [run #439](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51895627620): Linux production-contract, Windows contract and SVG/FFmpeg smoke all PASS.
- Blender Native [run #48](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51895627574): Linux Blender 5.0.1 asset/rig/EEVEE/save/reopen/technical-QA smoke and Windows Blender 5.3.0 rig/native save/reopen smoke PASS.
- R2 bounded startup recovery (three attempts), R4 bundled four-mesh CC0 starter library, R5 rigged character/walk-cycle generation and action-preserving BLEND import, R6 A/V timing checks, and R7 external Blender preview are implemented.
- A later CI-only correction removed duplicate Windows R3–R8 test invocations. Its validation is tracked by the active G0 run [#51896249931](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51896249931); do not mark that workflow correction PASS until all three jobs complete.

These hosted checks do not replace live Nemotron inference, OS-level process sandbox review, target Windows workstation GPU/EEVEE verification, human visual/audio/animation review or explicit owner acceptance. Release/deployment remains prohibited until all mandatory gates pass.


## Renderer subprocess regression gate — 2026-12-26

All renderer process launches must pass through `run_bounded`, use `shell=False`, set an explicit positive timeout, and retain stdout/stderr needed for diagnostics. Tests cover POSIX process-group termination, Windows `taskkill /T` tree termination, successful completion, invalid timeout rejection, and the Blender/FFmpeg timeout call sites. The G0 production, Windows and SVG/FFmpeg jobs must all pass after any change to this helper. This gate verifies bounded process lifecycle behavior only; it is not evidence of an OS-level sandbox or network/filesystem isolation.


## CI checkpoint — 2026-12-26

G0 #479: PASS 3/3 on `d74c03c98e2c6c2b4fed807f8d7c3debf466dcd5`; Linux production-contract, Windows contract and SVG/FFmpeg smoke all succeeded. The bounded process supervisor suite is now included in both Linux and Windows jobs. G0 #480 caught a Windows test-fixture error because the POSIX test patched unavailable `os.killpg`; the test is now platform-gated, and the Windows-specific tree-termination test remains active. G0 #481 passes 3/3 with the process supervisor tests passing on both platforms. These checks validate timeout/process-tree handling, not an OS-level security sandbox. Filesystem/network isolation and resource quotas remain open.


## Process termination fallback and renderer timeout QA — 2026-12-26

G0 #482 passed 3/3 on commit 114df73f3c21fb04b27585b670ec6ad8a6b0f98d. Linux and Windows both passed the bounded process supervisor suite, including fallback coverage when POSIX killpg or Windows taskkill fails. The helper then attempts direct-child termination. This remains best-effort cleanup, not a security sandbox or a guarantee against detached/escaped descendants.

The next implementation commit normalizes Inkscape timeout exceptions: 30 seconds for capability detection and 120 seconds per rendered frame. Tests now cover both timeout paths. G0 #483 and Blender Native #57 are the required CI gates for that code change; their results must be checked before marking this follow-up PASS. OS-level filesystem/network isolation and CPU/memory quotas remain NOT IMPLEMENTED.


### Inkscape timeout CI result — 2026-12-26

G0 #483 is PASS 3/3 on implementation commit 1df407dc5327f035ff66add04dce024ab248a832. Linux and Windows contract suites and SVG/FFmpeg smoke all passed, including the new timeout normalization tests for Inkscape detection and frame rendering. Blender Native #57 passed separately on the same implementation commit; Linux real asset import/EEVEE render/native save-reopen and Windows native project save-reopen both succeeded.


## Cross-platform Blender and bounded process cleanup verification — 2026-12-26

Blender Native [run #57](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51909648590) passed 2/2 on implementation commit `1df407dc5327f035ff66add04dce024ab248a832`. Linux completed the real asset import, EEVEE render, native `.blend` save/reopen and evidence upload. Windows completed Blender installation, native project save/reopen and evidence upload. Hosted smoke evidence is available as the two run artifacts; target-workstation GPU/driver acceptance and human visual review remain separate gates.

A further timeout-cleanup audit found that surviving descendants can retain inherited stdout/stderr pipe handles even after best-effort tree termination. `run_bounded` now bounds its post-termination pipe drain and child wait, closes remaining pipe handles if the drain deadline expires, and makes a final bounded direct-child termination attempt. A regression test covers the pipe-held-open case. This prevents the cleanup path itself from waiting indefinitely; it does not make descendant termination reliable and does not create an OS-level sandbox.

G0 [run #489](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51910325860) passed 3/3 on validation commit `527cd3f45cda5a3e1e963ece6a3f4392389aa0dc`: Linux production-contract, Windows contract (including R1–R8 suites and the bounded process supervisor suite), and SVG/FFmpeg smoke all succeeded. This confirms the latest timeout-cleanup test change across both OS jobs. OS-enforced filesystem/network isolation, CPU/memory quotas, live NVIDIA NIM inference, target-workstation GPU validation and owner acceptance remain open.


## S1 OS-enforced execution sandbox — implementation and acceptance gate

Status: **PARTIAL — Linux Bubblewrap backend implemented and integration-tested; Windows backend and broader process-path integration remain blocked/open.**

- `run_bounded` provides bounded process lifecycle handling only. ToolGateway path scopes and minimal environment variables do not isolate filesystem access, network access, CPU, memory, or detached descendants.
- Linux target: Bubblewrap-backed mount/user/PID/network namespace isolation with read-only runtime mounts, explicit workspace write access, isolated temporary storage, and capability checks. Agent-required mode must fail before launch if Bubblewrap or required namespace support is unavailable.
- Windows target: verified AppContainer/restricted-token execution with filesystem ACL and network restrictions. Job Objects alone do not meet this requirement. Required mode remains blocked until actual OS enforcement is demonstrated.
- Required adversarial acceptance: workspace writes succeed; writes outside the workspace fail; network egress is denied; configured resource limits are effective; child/descendant processes remain contained; missing backend causes pre-launch refusal.
- CI mocks validate policy decisions and command construction only. At least one actual integration job per supported OS must demonstrate enforced isolation. A platform without a verified backend is reported BLOCKED, never PASS.
- Do not enable agent-controlled executable operations on an unsupported platform by silently falling back to ordinary subprocess execution.

### S1 verified implementation evidence — 2026-12-26
- `cinematic_studio/core/sandbox.py` builds a Bubblewrap command with user/PID/network namespace isolation, a read-only host-root mount, an explicit writable task workspace, and private tmpfs locations for temporary/home/runtime paths.
- `ToolGateway.tests.run` requires this backend. A missing backend or unsupported OS returns `blocked` before process launch; no unsandboxed fallback is attempted.
- `tests/test_execution_sandbox.py` ran against real Bubblewrap on Linux and verified workspace write success, host-root write denial and unavailable network access. It also verifies fail-closed behavior when Bubblewrap is missing and when the platform is unsupported.
- `tests/test_tool_gateway.py` verifies the gateway does not call the process supervisor when the required sandbox backend is unavailable.
- G0 run [#51912197113](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51912197113): **PASS 3/3** on `f0589d63c700ea58c5e0a2a308f03ebc812c2c6d`.
- **Not yet verified/implemented:** Windows AppContainer/restricted-token backend; CPU and memory quotas; full descendant/resource adversarial matrix; routing Blender preview/render and all other agent-controlled executable paths through the sandbox. The host root is read-only but remains visible, so confidentiality against reading all host paths is not claimed.
- S1 remains **PARTIAL**. Windows required-mode execution must remain blocked. Do not mark the security acceptance gate complete.


## Current finalization checkpoint — 2026-12-26

Authoritative remote checkpoint: branch `main`, implementation SHA `e78fe81d4dabb55410ec062a015936fbd02873a7`; latest G0 [#51913894632](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51913894632) PASS 3/3 (Linux production contract, Windows contract, SVG/FFmpeg smoke). The corrected Linux Bubblewrap PID-namespace integration test is included in this passing run.

Release is still **BLOCKED / NOT ACCEPTED**. Windows agent execution remains fail-closed because no verified Windows OS sandbox backend exists; CPU/memory quotas and full descendant adversarial coverage remain open. Live NVIDIA NIM inference, current-HEAD Blender Native rerun, target Windows GPU/driver verification, human visual/animation/audio review, clean-machine packaging, licence decisions and explicit owner acceptance are not evidenced. Earlier Blender Native evidence is run [#51909648590](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51909648590), PASS 2/2 on the earlier SHA `1df407dc5327f035ff66add04dce024ab248a832`; it must not be represented as a current-HEAD run.

No deployment, release, publishing, pilot, branch creation or new feature scope is authorized. This checkpoint supersedes older status statements where they conflict; historical evidence remains historical.


## Authoritative one-session blocker closeout — 2026-12-26

Validated implementation SHA: `480c95a3f1643baedf75aced5d37579e46cb1b09`.

- G0 [#51917471197](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51917471197): PASS 3/3 (Linux production contract, Windows contract, SVG/FFmpeg smoke).
- Blender Native [#51917471181](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51917471181): PASS 2/2 (Linux asset import/EEVEE render/native save-reopen; Windows native save-reopen).
- Linux Bubblewrap enforces inherited `prlimit` caps: CPU 120s, address space 4 GiB, file size 1 GiB, process count 64, and open files 256. Integration tests verify the effective limits inside the isolated process, plus workspace-only writes, read-only host root, PID/network isolation and hidden runner home.
- G0 and Blender Native workflow path filters now include the controlling documentation and `docs/**`, ensuring a docs-only acceptance checkpoint triggers fresh CI.

Remaining release gates are still explicit: Windows OS sandbox backend is not implemented (agent execution remains fail-closed); live NVIDIA NIM inference needs protected owner credentials; physical Windows GPU/driver testing, human visual/animation/audio review, clean-machine install, licence decisions and owner acceptance require the target environment or owner. Linux host root is read-only but visible, so no host-read confidentiality claim is made. Product remains NOT RELEASE-ACCEPTED; no deployment/release is authorized.

## Browser pilot CI and acceptance extension — 2026-12-26

The G0 workflow now includes `web_api/**`, Docker packaging files and a dedicated Browser API contract test step. The API tests cover public health, bearer-token enforcement, schema rejection before queueing, human-approval rejection, request-size limits and invalid job identifiers. CI syntax-checks the API module. These tests do not claim that a real render was executed.

Browser pilot acceptance must additionally verify: Docker image build on the selected host architecture; accepted Blender/FFmpeg/Inkscape versions; persistent volume behavior across restart; one known-good approved Production JSON rendered by the actual Blender worker to a non-empty MP4; exact SHA-256 agreement for the downloaded artifact; and separate human visual/audio review. Multi-user/public production is blocked until durable queueing, account ownership, tenant isolation, per-job sandboxing, object storage, quotas and HTTPS secret management are implemented and tested. A green API unit-test job is not cloud-render acceptance.


## Browser durable queue and worker acceptance — 2026-12-26

New automated coverage:
- `tests/test_web_api.py`: approved manifest persists and is queued before worker dispatch; write failures fail closed; authenticated recent-job endpoint.
- `tests/test_job_store.py`: SQLite persistence across store instances, atomic claim, concurrent claim uniqueness, worker restart recovery, terminal completion persistence and queue bound.
- `tests/test_worker.py`: first-run dispatch, recovery through orchestrator resume, and worker exception recording.
- G0 executes all three test modules and syntax-checks `web_api/app.py`, `web_api/job_store.py` and `web_api/worker.py`.

Operational acceptance constraints:
- API and worker must share the same persistent volume and exactly one worker replica is supported.
- Queue restart recovery must be tested together with the orchestrator job-state resume path.
- Docker build and renderer executable presence are packaging checks only, not evidence of a valid MP4 render.
- Latest G0 #51932723329 on `6fcc100a85f766d06e142899cd9cfe6c83ef29b8` was still running at the time this record was written; do not infer a pass from earlier SHA runs.
- No multi-user authorization, cloud object store, GPU render, or hosted browser-to-MP4 acceptance is claimed.


### Job cancellation and SQLite migration tests — 2026-12-26

- API contract tests verify authenticated queued-job cancellation, rejection of running-job cancellation, and removal of the pending manifest only after successful cancellation.
- Job-store tests verify the CANCELLED terminal state, that cancelled jobs cannot be claimed, running jobs remain RUNNING when cancellation is attempted, and legacy queue schema migration preserves records.
- The initial migration fixture accidentally reused the test setup database and failed with "table already exists". The fixture was isolated into its own legacy workspace and its SQLite connection is explicitly closed. Latest G0 run [#51933192625](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51933192625) is queued for the corrected commit; its outcome is not yet known.


## Private shared-login and production acceptance correction — 2026-12-26

- The only interactive login is one shared team username/password configured with CINEMATIC_USERNAME and CINEMATIC_PASSWORD. There is no account administration, OIDC, token issuance, project membership or tenant isolation requirement.
- Authenticated team members share the same job history and local workspace. Credentials must remain in local environment configuration and never be committed.
- Keep the service on localhost or behind a trusted private HTTPS reverse proxy; Basic authentication is not suitable for public unencrypted HTTP.
- Latest G0 #586: SUCCESS, 4/4 jobs. Latest Blender Native #86: SUCCESS, Linux and Windows jobs.
- Linux Blender smoke: actual EEVEE asset import, rigged character import, native .blend save/reopen and two rendered frames; technical QA remains review_required.
- Windows Blender smoke: native save/reopen and rigged character verification passed, but rendering was explicitly skipped because the hosted runner has no supported render device.
- Final release remains blocked until the target Windows workstation produces and reopens a real scene, renders actual frames, creates a playable MP4, and passes human visual/audio review. Live Nemotron/Gemini provider acceptance is optional only if those services are enabled; no live inference is claimed by CI.


## Marathon 2 worker runtime manifest QA

- G0 Linux and Windows contract lanes execute `tests/test_worker_runtime_manifest.py` together with Cloud Contract v1 tests.
- Required negative cases: mutable/unpinned image digest, root worker, invalid resource bounds, unrestricted network policy, unknown fields, and GPU without explicit accelerator label.
- Manifest validation is metadata validation only. It does not prove an image was built, signed, scanned, or executed.
- Cloud runtime acceptance remains blocked on provider/region/cost approval, managed queue and object storage adapters, identity/authorization, isolated worker scheduling, image attestation, and an explicitly approved staging E2E run.
