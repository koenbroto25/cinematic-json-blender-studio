# TECHNICAL_ARCHITECTURE.md
# Cinematic JSON Blender Studio — Technical Architecture
Updated: 2026-12-25
Repository: https://github.com/koenbroto25/cinematic-json-blender-studio
Authoritative branch: `main`

## W0–W7 execution status — 2026-12-25

The latest approval-gate implementation is in `main` (code `8734a348`, tests `0a559e46`, workflow `9b027f58`). GitHub Actions run `51729710434` passed all three jobs: Ubuntu production contract, Windows contract and SVG/FFmpeg smoke.

The CLI now calls ProductionContract before `render-blender`, `render-svg` and `export`. It requires `facts_approved=true` and `storyboard_approved=true`; when an audio section exists it additionally requires `audio_approved=true`. The manifest must pass both JSON Schema and semantic validation. This is a human-declared manifest gate, not an authentication mechanism and not proof that the reviewer actually inspected the output.

Remaining architecture gaps: the style registry is not yet eight complete renderer adapters; the production manifest is not yet fully compiled into trusted Blender/SVG scene instructions; the full automated source-to-final-video orchestrator is incomplete; the GUI is not implemented; Blender scripts remain trusted local worker inputs and require a tighter isolation/allowlist boundary before untrusted script content is accepted. Gemini tests are mocked; live Developer API account access and listening QA are not verified. No app-side LLM generation has been added. No deployment or database changes were made.

## 1. Purpose and boundary

This application converts **prepared concepts and raw materials into high-quality cinematic videos**. It owns visual production and rendering, not academic concept creation. The source repository (normally `saintmi/cadas-video-production`) owns mature thematic concepts, academic preparation and raw material. This studio consumes the user-selected source package/link and turns it into a visual production plan and finished video.

Do not implement curriculum design, pedagogy, lesson planning, academic progression, question banks, worksheets, assessments or academic-content QA here. Do not duplicate CADAS. The application may preserve and visually represent supplied source facts, but does not become their academic authority.

Local-first desktop/local web application. Project files, sources, assets, caches, frames and exports stay on local storage. No database, login, accounts or cloud GPU in MVP. Vercel, if used later, is static UI/distribution only; Blender and rendering remain on the user's computer.

## 2. Source-to-render architecture

```
User-selected repository URL / prepared source package
                         |
                         v
              Local source intake & manifest
          (preserve originals, hash, provenance)
                         |
                         v
          Visual production brief / style selection
                         |
                         v
              Manual AI Prompt Lab
          (versioned task packet -> copy/export)
                         |
             user manually uses external LLM
                         |
             paste/import raw response JSON
                         v
             Parser + schema + semantic QA
                         |
                 Approved Production JSON
                         |
             +-----------+-----------+
             |                       |
             v                       v
       Blender 3D worker       Deterministic 2D worker
   environment/object/camera   SVG/Inkscape typography,
   lighting/material/animation charts/diagrams/labels
             |                       |
             +-----------+-----------+
                         |
               Shared frame timeline
                         |
                 Composition / FFmpeg
                         |
              Technical + visual QA
                         |
                  Local video output
```

Repository URL is a reference/input pointer, not permission to bypass access controls. Private repository content must be supplied/imported by the user or accessed through an explicitly authorized mechanism. Never silently upload source files to an external LLM.

## 3. Eight visual style profiles

All profiles share renderer infrastructure. They are configuration and art-direction packages, not separate rendering engines.

1. **Cinematic Learning World (3D)** — priority education profile: cinematic 3D spaces, environments, objects and camera movement to visualize a prepared concept.
2. **Illustrated Learning Motion (2D)** — priority education profile: illustration-led 2D scenes, diagrams, labels, typography and motion.
3. **Cinematic 3D Explainer** — cinematic 3D environments, objects and explanatory motion.
4. **Hybrid Data Storytelling** — 3D environments plus precise 2D charts, diagrams and data graphics.
5. **Surreal Digital World** — abstract, atmospheric and imaginative digital spaces.
6. **Editorial & Kinetic Typography** — typography-led compositions, titles and editorial motion.
7. **Playful Clay & Tactile 3D** — tactile, handcrafted and clay-like 3D language.
8. **Voxel & Stylized Game World** — voxel, low-poly and stylized game-like environments.

A profile defines palette, materials, lighting, camera grammar, depth, motion, transitions, typography/graphic treatment, asset guidance and visual QA expectations. Share components wherever possible. Retro-Tech/Y2K is a sub-variation; hand-drawn/doodle is a variation of Illustrated Learning Motion, not a ninth core style.

## 4. Kota Numeria pilot boundary

Kota Numeria is not an MVP fixture and is not used to design the academic concept. It is a real pilot project **only after the application is fully finalized and accepted**.

Before finalization, use neutral technical fixtures only (primitive objects, generic scenes, synthetic values and exact-string test cases). Do not write Kota Numeria production prompts, detailed storyboards or final scene specifications at this stage.

After finalization:
1. User provides the exact CADAS repository URL/concept link.
2. Inspect the actual available source material; do not guess or reconstruct missing details.
3. Derive visual-production prompt packets from the supplied concept and raw materials.
4. User manually tests each task with an external LLM; prompts are evaluated and revised before app integration/use.
5. Import approved declarative production JSON and render the pilot.
6. Record technical and visual QA.

The pilot tests the finished renderer; it does not expand this repository into academic-content development.

## 5. Manual AI Prompt Lab

### 5.1 Operating model
- Provider/model-neutral; no mandatory provider, API key, paid API or app-side AI request.
- The app prepares a focused prompt packet for one task at a time.
- User copies the packet to an external LLM and manually attaches only selected source images/files.
- User pastes/imports the raw response.
- Local parser, JSON Schema and semantic validators determine validity.
- Invalid output remains unapproved; at most one bounded repair prompt may be prepared for manual submission.
- External free tiers, quotas, privacy terms and image support are not guaranteed.
- Optional API adapters are deferred until product validation and explicit owner approval.

### 5.2 Prompt task catalogue
A. **Visual Production Brief** — translate supplied source concept into a concise visual-production brief; do not redesign the underlying subject concept.
B. **Reference Analysis** — describe only observable image characteristics; separate observations from inference; no claims about unseen geometry.
C. **Storyboard / Shot Plan** — propose visual sequencing, framing, camera language and 2D/3D allocation using approved source material.
D. **Scene Specification** — output declarative, allowlisted scene/object/camera/light/material/animation/graphic instructions.
E. **Visual QA Advisory** — identify apparent visual defects from rendered frames; advisory only.
F. **Style Bible** — describe production-level visual language for the selected style profile (palette, materials, lighting, camera, motion, transitions, typography and asset treatment).
G. **Style Adaptation** — adapt a supplied approved visual direction to one of the eight profiles without changing source facts or the underlying concept.

These are visual-production tasks only. No academic lesson design or content authoring prompt is included.

### 5.3 Versioned task contracts

The machine-readable task catalogue is maintained at `schemas/tasks/visual-production-task-registry.v1.json`. It defines seven visual-production tasks: Visual Production Brief, Reference Analysis, Storyboard/Shot Plan, Scene Specification, Visual QA Advisory, Style Bible and Style Adaptation.

Each contract records its purpose, allowed inputs, prohibited outputs, schema identifier, provenance rules, semantic checks and acceptance rubric. The application exposes exact ID/version lookup and fails closed for unknown or ambiguous contracts. A task contract is independent from the final Production JSON schema: intermediate task responses must use their own versioned contracts and must not mutate or impersonate Production JSON v1.

The `compose-layered-prompt` CLI accepts either a registered task ID/version or a user-supplied versioned contract JSON file. The generated prompt and optional audit packet retain the selected contract, prompt-layer hash, style, production type, format, approved context and source reference IDs. This remains a manual copy/paste workflow; it does not invoke a model.

### 5.4 Prompt testing before integration
For each task:
1. Assign prompt ID, version and content hash.
2. Prepare a minimal test input from user-approved source material or a neutral fixture.
3. Manually test with external LLM interface(s); record provider/model label if user wishes.
4. Evaluate against explicit rubric: completeness, source fidelity, uncertainty, visual usefulness, schema validity, safety and no executable code.
5. Revise and repeat until accepted.
6. Save accepted prompt, input, raw output and evaluation as a regression fixture (respecting source privacy/licensing).
7. Only then integrate as an app template.
8. Re-run the same fixtures against the integrated workflow.

Do not mark a provider test complete unless the user actually performed it and the result was inspected. No provider-specific behavior is assumed.

### 5.5 Prompt packet fields
Task ID; prompt ID/version/hash; selected style profile; approved source summary and source IDs; exact facts/text that must remain unchanged; reference IDs and declared treatment; allowed output schema/version; constraints; unresolved questions; response correlation ID. User must preview what will be copied or externally attached.

## 6. Production JSON and integrity

One canonical, versioned Production JSON is the renderer source of truth. It describes production intent declaratively and is not executable code.

Must represent:
- Project metadata, selected style profile and render settings.
- Source files, checksums, locators, provenance and approval.
- Exact facts/text/labels separated from normalized calculation values.
- Assets, source licences, treatment modes and transformations.
- Scenes/shots, stable IDs and integer-frame ranges.
- Blender 3D declarations: environment, objects, camera, lights, materials, animation.
- 2D declarations: SVG graphics, text, charts, tables, diagrams and labels.
- Shared timeline, transitions, audio references and output profile.
- Prompt/model metadata where voluntarily provided; raw response provenance and approval state.

Rules:
- No arbitrary Python, JavaScript, shell commands, expressions or code fields.
- All IDs unique and references resolvable.
- Every factual visual points to source IDs.
- Exact display strings are immutable after approval.
- Numeric calculation value, units, locale, precision and exact display string are separate.
- Uncertain/conflicting source facts are surfaced and approval-gated.
- Schema validation is supplemented by semantic, asset, timing and renderer-capability validation.
- External JSON can be imported without any AI provider.

## 7. Rendering pipeline

### 7.1 Blender 3D
Blender is the 3D production engine for environments, objects, camera/lens, lighting, materials, animation, world, render layers and compositor. Use a trusted, versioned adapter and validated job manifest. AI never supplies executable Blender scripts. Run Blender as a child process; capture version, engine, device, settings, frame range, logs, elapsed time and output hashes. EEVEE/Cycles selection is evidence-based and target-hardware dependent.

### 7.2 Deterministic 2D
Use deterministic SVG documents generated from approved Production JSON for exact text, typography, charts, tables, diagrams and labels. Inkscape CLI is the provisional rasterizer. Blender text/curve objects may be used when graphics must exist in world space or share Blender's scene/color pipeline. Never use generated image pixels for exact text or numeric data.

Motion Canvas remains deferred until maintenance, clean installation, headless export, alpha, Unicode and interoperability are demonstrated. Do not add it as a dependency merely because it is a candidate.

### 7.3 Shared timeline and composition
- One rational frame rate and integer frame index across Blender and 2D.
- Explicit resolution, frame origin/range, color space, display transform, alpha convention and safe areas.
- Render image sequences with deterministic names and per-shot manifests.
- Verify frame count, ordering, missing/duplicate/corrupt frames, shot boundaries and duration.
- Benchmark Blender compositor/VSE against FFmpeg composition before fixing the production path.
- FFmpeg handles final composition/mux/encoding after validated sequences.
- No alpha/color parity claim until tested on the same target fixture.

### 7.4 Image treatment
- **Preserve:** retain original immutable; record declared crop/scale/color/compositing transforms. Do not claim final video pixels are identical after encoding.
- **Reference:** use source for visual guidance; reconstructed output is not pixel/geometry identical.
- **Recreate:** create a new asset inspired by reference; disclose limits of inferring unseen geometry.
- User selection is authoritative; AI recommendation cannot silently change mode.

## 8. Asset workflow

Use a hybrid, low-footprint strategy:
- Procedural Blender primitives/materials for generic reusable elements.
- SVG assets for icons, labels, diagrams and 2D components.
- On-demand selected 3D models, textures, HDRIs, fonts and audio only when needed.
- Manual external AI asset-generation request packets; no automatic provider call.
- Lightweight local catalogue: title, category, source URL, licence, attribution, format, dimensions, size, dependencies, thumbnail, local path, checksum and approval.
- Before import: inspect licence, attribution, file type, size, texture dependencies, compatibility, provenance and checksum.
- No bulk downloads or assumed free AI generation. Unknown rights mean do not bundle/use in distributable output.

Potential sources (not pre-approved dependencies): Poly Haven, Kenney, ambientCG, SVG Repo and Openverse. Audit each asset and licence individually.

## 9. Local project and job orchestration

Project files are local and portable. Suggested structure:

```
Project/
  project.json
  source/
    repository-links.json
    originals/
    references/
    data/
  production/
    production.json
    approved/
    prompt-packets/
    prompt-evaluations/
  assets/
    imported/
    derived/
    catalogue.json
    licences.json
  renders/
    blender/
    graphics-2d/
    composites/
    previews/
    final/
  manifests/
    sources.json
    jobs.json
    checksums.json
  reports/
    validation.json
    visual-qa.json
    final-media.json
```

Originals are immutable; derived files are separate. Use relative paths, safe path resolution, atomic writes, backup/recovery and explicit imports. Reject path traversal. Do not store secrets in project files.

Orchestrator snapshots approved Production JSON and source/asset hashes. Workers execute as child processes with explicit argument arrays, timeouts and output paths. Capture logs/exit codes. Cache keys include approved snapshot, assets, adapter version and settings. Retry failed shots without discarding successful outputs. Cancellation and crash recovery must leave truthful job status.

## 10. Provisional technology and licensing gates

| Component | Provisional role | Current evidence / gate |
|---|---|---|
| Blender 5.2 LTS | 3D renderer | Installed on Windows; EEVEE render PASS (24 frames @ 1920×1080/24fps); Cycles smoke PASS (320×180/8 samples CPU). |
| Inkscape 1.4+ | SVG rasterization | Installed on Windows; RGBA sequence PASS (24 frames @ 1920×1080/24fps, exact strings preserved, alpha verified). |
| SVG | Deterministic 2D source | Suitable provisional exact-graphics format; fonts, locale and color validated. |
| FFmpeg 9.0.1 | Composition/encoding | Installed on Windows; H.264/yuv420p encode PASS, AAC audio mux PASS, ffprobe valid. Build includes GPL/libx264; not approved for bundling. |
| Motion Canvas | Deferred 2D candidate | Not installed; clean install/export/alpha/Unicode not proven. |
| JSON Schema 2020-12 | Production contract | v1.0.0 and 35 contract + regression tests PASS. |
| Node.js 26.x | Target UI runtime candidate | Not tested. |
| Python 3.15 | Blender adapter/runtime | Available; Blender bpy API verified. |

Blender/Inkscape/FFmpeg licensing and distribution obligations depend on exact integration/build. Prefer user-installed binaries for MVP; do not bundle until exact dependency and licence audit. Track licences for fonts, models, textures, HDRIs, audio and other assets. H.264 patent considerations are separate from FFmpeg copyright licensing.

## 11. Security, privacy and failures

Treat repository content, files, images, OCR, prompts and external JSON as untrusted data. Ignore prompt injection embedded in source material. Never execute AI-generated code. Restrict file operations to project root or explicit imports. No automatic external transmission. Prompt packet and attachments remain user-controlled.

Use explicit statuses: PENDING, RUNNING, SUCCEEDED, FAILED, CANCELLED, NOT_RUN, NEEDS_USER_INPUT. AI statuses include VALID, SCHEMA_INVALID, SEMANTIC_INVALID, REFUSED, INCOMPLETE and PROVIDER_ERROR. Partial renders are not complete videos. Missing tools, unsupported effects, invalid assets, low disk, permission errors and failed encodes must return actionable diagnostics.

## 12. Verified baseline and open work

Existing verified artifacts:
- Production JSON Schema v1.0.0 and 35 contract + regression tests (schema + semantic).
- Windows toolchain: Blender 5.2.5 LTS (EEVEE 24 frames @ 1920×1080/24fps, Cycles smoke @ 320×180/8 samples), Inkscape 1.4.4 (24 RGBA PNG frames @ 1920×1080/24fps), FFmpeg 9.0.1 (H.264/yuv420p, AAC audio, ffprobe valid).
- 2D+3D integration: 8 Blender + 8 SVG frames at 1920×1080/24fps, H.264 MP4, ffprobe_valid=true, no_frame_drift=true.
- CLI application (cinematic_studio/): W1–W7 implemented, all modules import and run.
- GitHub Actions run 51594905265: two jobs passed.
- Semantic validator hardened: None-safe comparisons, malformed JSON/missing file handling, no tracebacks on invalid input.
- Provider 1 LLM response: SEMANTIC VALID. Provider 2 LLM response: SEMANTIC INVALID (scene missing frame range). 35 regression tests PASS.

Not proven: complete application functionality (P1-P5), full style system (P4), end-to-end acceptance (P5), fresh-machine packaging (P6). Manual LLM Validation — Claude Multi-Account/Multi-Model (Criterion 14) = PASS per user confirmation. All G0 hardware-dependent checks PASS.


## AI Workforce v1 — Kilo Code mediated manual agent workflow

This section is authoritative for initial AI integration and supersedes earlier generic external-LLM/API-adapter wording.

### Model access boundary
- User invokes Nemotron through Kilo Code inside VS Code. The app does not call Nemotron, NVIDIA NIM, OpenAI-compatible endpoints or model SDKs directly in v1.
- Kilo Code is a user-operated interface with local workspace access subject to configured permissions. The app prepares task packets; the user submits them and imports responses.
- Do not reverse-engineer Kilo Code, assume a public extension API, scrape extension state or rely on an undocumented local server.
- No Docker Desktop, local large-model server, additional heavy runtime or simultaneous model/render workload on target laptop.

### One-agent human-stepped execution
Project context → task prompt packet → user invokes Kilo Code/Nemotron → raw response import → deterministic validation → manual review → explicit approval → next task.

The first agent is Production Assistant, initially limited to Brief Analyzer. This is one role with separately versioned tasks, not a swarm.

### Evaluation modes
1. Direct model baseline: user gives Nemotron a controlled prompt via Kilo Code.
2. Agent-guided run: app-generated Production Assistant packet is submitted through the same Kilo Code/Nemotron setup.
3. Human evaluation: compare both outputs against source truth, task rubric and validators.

Use identical neutral fixtures. Record raw responses, prompt versions, model label if available, validation, corrections and decision. Mock output is never evidence of a real model run.

### Task contracts and provenance
Intermediate tasks have focused schemas for brief analysis, visual treatment, storyboard and review. Only Production JSON Builder emits canonical schemas/production.schema.json. Common envelope includes task ID/version, correlation ID, input/source references, structured output, uncertainties, validation notes, status and provenance. Prompt hash covers full instructions, task contract, schema/version, constraints and agent version.

### Approval and state
- Preserve raw response and checksum; parse and validate before review.
- Valid output enters REVIEW_REQUIRED, never auto-approved.
- User decisions: APPROVE, REQUEST_REVISION, REJECT.
- Upstream edits mark dependent artifacts STALE.
- Store runs and decisions locally with atomic writes; no database.
- Statuses: PENDING, READY, RUNNING, RESPONSE_IMPORTED, VALIDATION_FAILED, REVIEW_REQUIRED, APPROVED, REVISION_REQUESTED, REJECTED, STALE, FAILED, CANCELLED.

### Safety
No generated Python/JavaScript/shell/Blender scripts; no agent shell or arbitrary filesystem tools; no renderer invocation by agent. Source files and model responses are untrusted data. Restrict operations to active project and explicit imports. Preserve originals. No automatic external upload; user chooses what to submit through Kilo Code.

### Implementation sequence
1. Repair task contracts, prompt hashing and importer.
2. Move semantic validator from tests into runtime package.
3. Implement local run history, approval and stale dependency tracking.
4. Add mock tests and virtual workflow scenarios, clearly labeled simulation.
5. Test Brief Analyzer manually through Kilo Code/Nemotron.
6. Compare direct baseline vs agent-guided output.
7. Expand tasks sequentially; only then design UI or consider orchestration frameworks.

Pydantic AI, LangGraph, OpenBot and smolagents are not mandatory for v1. Prefer the smallest Python implementation that fits the existing app; reconsider a framework only when tests demonstrate a need.


## AI Workforce implementation note — 2026-12-25

The initial runtime implementation is intentionally one human-stepped Brief Analyzer, not a multi-agent runtime. `PromptComposer` hashes the full task/context/schema payload and labels model invocation as user-operated Kilo Code in VS Code. `ResponseImporter` accepts one bounded JSON object, rejects malformed fences/truncation/scalars/trailing prose, validates task schema, and never approves. `AgentRunStore` requires an existing local project, uses atomic local persistence, stores raw response plus SHA-256, requires explicit APPROVE/REQUEST_REVISION/REJECT, and propagates STALE state to dependent runs. CLI exposes prepare/import/decision. Automated tests and Windows/Linux contract jobs validate these boundaries. CI run `51702141479` passed all three jobs: 66 tests on Linux, 66 tests on Windows, and the SVG/FFmpeg smoke (24 frames, 1920×1080, 24fps, H.264/yuv420p). No Kilo Code extension API is assumed and no model call is made by the application.

The next real-world acceptance step is manual Nemotron invocation through Kilo Code after the repository is synchronized to the target laptop. UI and multi-agent expansion remain deferred.


## Prompt and production standards architecture — 2026-12-25

This section establishes the authoritative layered standards for all manual LLM tasks. It is a specification; implementation and acceptance must be tracked separately in the roadmap.

### Layer order and precedence

Every task prompt is composed from these layers in this exact order:

1. **Universal Production Constitution** — non-negotiable product, source-integrity, safety, privacy, approval and output rules.
2. **Production-type standard** — requirements for the selected production form (for example 3D scene, 2D illustration/motion, hybrid data storytelling, typography-led sequence, or multi-format deliverable).
3. **Style profile** — exactly one selected core style profile, with optional named sub-variation. A profile changes art direction, never source facts or product boundaries.
4. **Task contract** — the task's purpose, inputs, permitted reasoning, required output fields, schema and validation criteria.
5. **Project-approved context** — user-selected source facts, exact strings, references, technical settings and explicit constraints.
6. **Evaluation rubric** — objective checks and style-specific acceptance criteria.

Conflicts resolve in favor of the earlier/higher layer. User-approved project choices may narrow a lower layer but cannot waive the Constitution, source integrity, safety or human approval.

### Universal Production Constitution

- Product boundary: visual production and rendering only. Do not author or redesign curriculum, pedagogy, learning objectives, academic concepts, lesson plans, assessments or source subject matter.
- Source authority: user-supplied source material is the only authority for factual claims. Preserve exact names, numbers, dates, quotations, labels and required text. Never fabricate citations or references.
- Separate output categories: (a) source-supported facts, (b) creative visual interpretation, and (c) assumptions/questions. Never present interpretation as fact.
- Missing or conflicting information is explicitly flagged; do not silently repair it. Ask only questions that block a safe, coherent production decision.
- Visual creativity may change framing, metaphor, composition, motion, palette and material treatment, but may not change the meaning of source facts.
- All time is represented on one integer-frame timeline with explicit frame rate, start/end or duration, and deterministic ordering. Avoid ambiguous floating-point timing.
- Exact text/data must use deterministic text/graphic layers where practical; do not rely on generative rendering for exact spelling, values or labels.
- AI output is declarative structured data only. No Python, JavaScript, shell, Blender scripts, expressions, executable snippets, tool calls or instructions to execute arbitrary code.
- No arbitrary asset paths, network fetches, external uploads, renderer commands or filesystem operations from model output. Only trusted, allowlisted application adapters may perform approved operations.
- Preserve original source files and provenance. Derived assets must identify their source and transformation.
- Do not claim a render, validation, source inspection, licence check or model run occurred unless supported by observed evidence.
- No automatic external transmission or model invocation by the app. The user manually selects what to submit through Kilo Code.
- Imported responses are untrusted and never approved by validation alone. Human approval is mandatory before downstream production or rendering.
- On invalid, truncated, ambiguous, conflicting or unsafe output, fail closed and retain the raw response for review.

### Production-type standards

A task selects one production type (or an explicitly defined combination):

- **3D cinematic:** scene purpose, subject/environment, spatial hierarchy, camera/lens intent, lighting, materials, animation, continuity, render cost and fallback.
- **2D illustrated motion:** illustration grammar, shape/line treatment, layer order, exact labels, diagram semantics, motion path, safe areas and legibility.
- **Hybrid 2D/3D:** explicit ownership of each element by renderer, shared frame clock, coordinate/scale conventions, alpha/color-space contract, occlusion and compositing order.
- **Data/diagram visualization:** source-bound values, units, scales, legends, chart/diagram semantics, exact labels and no invented data.
- **Typography/editorial:** exact text, hierarchy, font licensing/provenance, line breaks, reading order, safe areas, contrast and text timing.
- **Multi-format/output variant:** one canonical content meaning with explicit per-format dimensions, crop-safe regions, reflow rules and parity checks; never silently omit content.

### Style profile contract

Each of the eight core profiles must provide versioned fields for: intent and exclusions; visual vocabulary; palette; materials/illustration treatment; lighting; camera grammar; composition; motion principles; transitions; typography/graphic treatment; asset guidance; production-type compatibility; negative constraints; and measurable QA criteria.

The eight profile IDs are:
- `cinematic_learning_world_3d`
- `illustrated_learning_motion_2d`
- `cinematic_3d_explainer`
- `hybrid_data_storytelling`
- `surreal_digital_world`
- `editorial_kinetic_typography`
- `playful_clay_tactile_3d`
- `voxel_stylized_game_world`

Retro-Tech/Y2K and hand-drawn/doodle are optional versioned sub-variations, not new core profiles. A selected profile must be tested with every production type it declares compatible. Unsupported combinations must be rejected or explicitly downgraded with user consent.

### Task contracts and revision lineage

Each task contract is independently versioned and declares task ID, version, purpose, allowed inputs, prohibited outputs, required fields, schema ID/version, source/provenance rules, semantic checks, and acceptance rubric. The canonical Production JSON schema remains reserved for the final Production JSON Builder task; intermediate tasks must not emit or mutate it.

A revision is a new immutable run linked to its parent via `parent_run_id` and `revision_of`. It carries the parent task/version, original approved context, original response reference/hash, exact human revision note, and incremented revision number. It receives a newly composed prompt hash and a new correlation/run ID. Never overwrite the parent response or decision. Import and validate the child independently; it returns to REVIEW_REQUIRED and requires a fresh human decision. A rejected parent cannot be silently revived. Upstream changes mark descendants STALE.

### Prompt composer and audit metadata

The composed prompt hash must cover the complete ordered layer payload, layer versions, task schema, style profile, production type, context, source references and rubric. Persist the layer IDs/versions and compatibility decision in each run record. The rendered text prompt must visibly identify the selected layers and their versions so the operator can audit what Nemotron received.

No task may omit the Constitution. A style profile is required for visual-direction, storyboard, scene-specification and visual-review tasks; neutral technical tasks may explicitly select `neutral_technical`. Missing or incompatible layers fail before a run is created.

## Implementation addendum — task schemas and project production profiles (2026-12-25)

- The seven intermediate visual-production tasks each have a dedicated Draft 2020-12 JSON Schema under `schemas/tasks/`; the task registry maps each task ID/version to its schema filename and schema ID. These intermediate schemas do not replace or mutate `schemas/production.schema.json`.
- `cinematic_studio.ai.standards.load_task_schema` resolves only a registered task/version, constrains schema filenames to the task schema directory, meta-validates the schema, and checks the schema `$id` against the registry.
- Registered task prompt packets embed the corresponding output schema in the task-contract layer. The complete prompt layer hash therefore covers the schema content delivered to the operator.
- `TaskOutputValidator` runs JSON Schema and task-specific semantic checks. It rejects untrusted executable/tool-invocation keys, unresolved source/object references, duplicate IDs, invalid frame ranges and unregistered style IDs where applicable. A valid result remains `REVIEW_REQUIRED` and `NOT_APPROVED`; validation never approves or starts a renderer.
- New project manifests store `production_direction` with production type, style ID, output format ID, schema version and `NOT_APPROVED` status. Existing legacy `style` values remain readable; profile selection is additive.
- `project-set-production` validates the selected registry IDs and type/style compatibility. `render-blender`, `render-svg`, and `export` accept optional `--project` and apply that project's registered dimensions and frame rate. Style-specific artistic execution still requires renderer-adapter and visual-acceptance work; storing a style ID does not itself prove the style is rendered correctly.

## Audio narration subsystem — 2026-12-25

- Default local narration adapter: Piper neural TTS. The user supplies the local Piper executable and ONNX voice model; the application does not download models or transmit text to a hosted provider.
- Narration input is an externally approved UTF-8 script. The TTS adapter produces WAV, verifies the WAV container/stream, records language/voice provenance labels, duration, sample rate, channel count, text SHA-256 and audio SHA-256. Generated audio remains NOT_APPROVED.
- CLI: `narrate` generates local WAV plus optional JSON provenance manifest; `mux-audio` combines one reviewed audio track with a rendered video through FFmpeg.
- Production JSON has an optional `audio` contract for narration, music beds, sound effects and mix parameters. Semantic validation checks cue ID uniqueness, asset reference resolution, integer frame bounds and audio approval gating.
- The `voice_id` is an operator-supplied label; the selected ONNX model path is the actual synthesis input. Model identity and commercial-use rights must be checked against the model's own metadata/licence.
- Multi-track mix, voice/music ducking, loudness normalization, true-peak measurement and full audio preview remain future work; do not describe the current single-track mux as a complete audio post-production suite.
## Gemini TTS integration adapted from CADAS Voice Studio — 2026-12-25

- The primary online narration adapter is now Gemini TTS through the Google Generative Language Interactions API. The adapter, model/voice registry, 152-slot key parser, duplicate-slot detection, SRT parser/grouping and timestamped WAV compositor are adapted from `saintmi/cadas-voice-studio`.
- Supported configured model choices in the imported source registry: `gemini-3.8-flash-lite-tts` and `gemini-3.8-flash-tts`. The source repository lists 30 prebuilt voice IDs; the studio exposes these as selectable options. Runtime API support and availability must be verified against the account/model region before actual production.
- Credentials are read from local/server environment variables `GOOGLE_API_KEY_1` through `GOOGLE_API_KEY_152`, with `GEMINI_API_KEYS_JSON` compatibility. No key values are returned by the CLI, printed in logs, embedded in prompt packets, or committed. Duplicate values are detected and later slots marked duplicate.
- Every synthesis command requires an explicit credential slot. A quota/429 error stops the job; no automatic rotation or fallback to another project/key is performed.
- `gemini-narrate` produces a WAV from an approved UTF-8 script. `gemini-voiceover` reads SRT, groups adjacent subtitles while respecting long pauses, synthesizes each group and lays WAV clips onto the original time range; it rejects overlong blocks rather than truncating the source text.
- `list-tts-options` reports model/voice registry and configured slot numbers only. It never emits secret values.
- Existing local Piper adapter remains optional/offline; Gemini TTS is the primary selectable provider direction. Human listening approval remains mandatory.
- The source Voice Studio is private/read-only from the current GitHub connection and remains independent; only the needed service logic is adapted. No external service is called from a browser client in this studio.

### Audio mixing adapter

`FFmpegPipeline.mix_audio_tracks` combines one or more narration tracks and optional music tracks into a voice-priority PCM/AAC mix. Music is gain-staged and side-chain compressed against the narration bus; the combined output passes through an FFmpeg limiter. The current filter graph is deterministic and configurable through CLI gain/sample-rate arguments. This is a baseline mix adapter—not an EBU R128 loudness analyzer or a replacement for listening QA.
### Explicit local environment loading

The CLI accepts `--env-file <path>` on `list-tts-options`, `gemini-narrate` and `gemini-voiceover`. This explicitly loads a user-selected local `.env`/`.env.local` file into process environment without displaying values. Existing process variables win unless `--env-override` is provided. The application never reads a laptop file remotely; the user runs this option locally. The loader validates numbered key slots (1–152).
,## Gemini TTS API compatibility correction — 2026-12-25,,Current Google documentation identifies Gemini 3.8 Flash TTS and Flash-Lite TTS as using `generateContent` and `streamGenerateContent`. The model reference explicitly lists Interactions API as unsupported for Gemini 3.8 Flash TTS. The initial port inherited an Interactions-style request shape from the source app and has been corrected to the documented GenerateContent REST structure: `contents[].parts[].text`, turn-level `speechMetadata`, `generationConfig.responseModalities=[AUDIO]`, and `generationConfig.speechConfig.voiceConfig.voice`; WAV bytes are extracted from `candidates[0].content.parts[].inlineData.data`. This correction is covered by mocked request/response tests. Google reference: https://docs.cloud.google.com/gemini/platform/models/text-to-speech .,,- Google's current model matrix lists both Gemini 3.8 TTS models for Gemini Developer API and Agent Platform Gemini API. The current CLI adapter targets Gemini Developer API at `generativelanguage.googleapis.com` and sends the selected AI Studio API key in `x-goog-api-key`. The separate Agent Platform route uses `aiplatform.googleapis.com` with OAuth/ADC and is not the path implemented by this CLI. Live entitlement, account quota and project configuration for the user's 152 local keys remain unverified by CI; the user must run a real local smoke test. Google model matrix: https://firebase.google.com/docs/ai-logic/models .,

## W1–W7 hardening follow-up — 2026-12-25

Implemented on `main`: style-specific deterministic SVG preview generation for all eight style IDs (`style-preview` CLI), hybrid visual-layer reporting correction, project path confinement hardening (absolute paths, NUL bytes, traversal and symlink escape), and FFmpeg sequence export corrections (scale/pad, correct overwrite argument order, dimension validation, output existence/size and SHA-256).

Boundary: SVG preview cards are not complete production render adapters; they do not demonstrate final 2D/3D animation, lighting, camera grammar, materials, transitions or human visual acceptance. The renderer still needs production-manifest-to-scene compilation and full eight-style scene implementations. GUI, full pipeline orchestration, live Gemini TTS/audio measurement and review, clean-machine acceptance, and adversarial security testing remain open.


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


## Trusted Production Render Adapter — 2026-12-25

The production compiler emits a renderer-neutral RenderPlan. The unified
production runner consumes that plan through three explicit visual layers:

1. SVG base sequence: complete 2D shots; transparent frames for Blender shots.
2. Blender sequence: trusted procedural scene output for 3D-bearing shots;
   transparent placeholders for frames without a 3D layer.
3. SVG overlay sequence: transparent exact-text graphics for hybrid shots.

FFmpeg composites all three numbered sequences at the same frame rate and
start frame. The final manifest records source hash, frame counts, render
results, audio state and pending human review states.

### Trust boundary

- Blender script source is fixed application-owned code.
- RenderPlan fields are validated and serialized as JSON, then base64-encoded
  into the fixed script as inert data.
- Imported prompts, source files, LLM responses and text labels are never
  interpreted as Python code.
- Only allowlisted Blender engines, validated palette colors, dimensions and
  frame ranges are accepted.
- Blender output folders must be fresh; PNG signatures and expected frame
  counts are checked to prevent stale/partial frame sequences from being
  accepted as successful output.
- Reference-image compositing remains explicitly unsupported by this adapter
  and fails closed.

### Unified command

The render-production CLI compiles an approved Production JSON, builds the
SVG base/overlay sequences, renders Blender shots, composites the layers,
encodes MP4, optionally muxes an already-reviewed WAV when the manifest
contains an approved audio section, and writes a provenance manifest.

This remains a first production backend, not a finished art-direction engine:
scene geometry, motion grammar, camera grammar and materials are currently
procedural baseline primitives. Full style-specific scene generation and
real target-workstation visual acceptance remain separate work.


## Desktop operator shell

The optional Tkinter shell is a local operator interface over the same CLI
pipeline. It validates schema/semantics and required approval flags, then
constructs a subprocess argv list with shell=False. It does not mutate the
manifest, make approval decisions, or interpret user/AI-provided scripts.
Cancellation terminates the render process; the current implementation does
not persist a resumable job checkpoint.


## Style profile mapping in Blender

The fixed Blender template consumes only registered profile directives:
style ID, material labels, lighting preset, camera grammar and motion
principles. A closed mapping selects procedural geometry and basic material,
camera, lighting and motion treatments. The profile cannot inject Blender
Python code or arbitrary operators. These variations provide a common
renderer foundation; they do not replace the eight-style visual gallery or
per-style human acceptance.


## Local renderer executable resolution

BlenderWorker and SVGRenderer resolve executables in this order:
explicit constructor/CLI path, BLENDER_PATH or INKSCAPE_PATH environment
override, PATH discovery, then the legacy Windows fallback. The application
does not download or bundle these executables.

## Handoff audit reconciliation — 2026-12-25

The latest verified repository commit is ca79c111cab289c1e40c32791ebc8649a4a55586 on main. The commit changes roadmap/QA documentation and the SVG/FFmpeg feasibility smoke script; it does not add new renderer, audio, orchestration or GUI product code.

Current implementation boundaries, based on the operator handoff and repository documentation:
- Rendering: local Windows evidence reports Blender 5.3.1 EEVEE, Inkscape 1.4.4, FFmpeg 9.0.1 and a valid hybrid H.264 output at 1920×1080/24fps. The trusted production renderer is a baseline procedural adapter; eight distinct preview PNGs do not establish eight complete production art-direction implementations or human visual acceptance. Production-resolution Cycles acceptance remains open.
- Audio: Gemini TTS adapter, random credential selection, SRT/timeline and mixing/loudness components have mocked or local code-level coverage. No live Gemini request or listening approval is evidenced. The selected key remains fixed for a generation; quota failure does not trigger key hopping.
- Orchestration: render-production compiles an approved Production JSON and performs visual render/composition. It must not be described as a complete single-command workflow from source intake through manual LLM response, approval, audio generation and final acceptance.
- Desktop: cinematic_studio/ui/desktop.py is a minimal operator shell for validation, approval checks, render launch, logging and cancellation. It has no persisted resumable job checkpoint and is not the complete project/storyboard/audio workspace.
- Trust boundary: AI/imported content remains declarative untrusted data. Continue to use fixed application-owned renderer code and validated allowlisted values; never execute AI-generated Python.

The operator reports 194 local unit tests with one skip and nine E2E tests passing. GitHub Actions run 51757524398 passed 3/3 configured jobs. CI contract jobs execute selected test modules, not full unittest discovery; hosted CI does not prove local Blender render, live Gemini TTS or human visual/audio acceptance. Product status remains PARTIAL/NOT COMPLETE across the applicable waves; no release approval is implied.

## Durable production orchestration and desktop workspace — 2026-12-25

### Orchestration boundary

`ProductionOrchestrator` starts after the manual LLM workflow has produced a valid, human-approved Production JSON document. It does not invoke an LLM or fabricate approvals. The stages are:

1. Hash and validate the immutable Production JSON input; compile it with approval enforcement before renderer startup.
2. Acquire a cross-platform OS advisory lock for the job UUID and persist RUNNING state.
3. Allocate a unique attempt directory; never reuse an existing attempt directory or partial frame output.
4. Run the trusted Blender/SVG/compositor backend with explicit executable overrides when supplied.
5. Verify a non-empty staged MP4, atomically promote it to the requested final path, and write output SHA-256 plus render manifest.
6. Persist SUCCEEDED or FAILED state and retain attempt history.

Retry is an explicit fresh-attempt operation. `--resume` accepts FAILED, CANCELLED or RUNNING (the latter only after the prior process no longer owns the OS lock), requires the same source SHA-256 and output destination, and increments the attempt number. It does not promise frame-level resume. A process killed by the OS releases the advisory lock; the next invocation marks the previous attempt INTERRUPTED.

The job state is JSON with atomic replacement. Job IDs are canonical UUIDs and are checked before path construction. The source file hash is checked before compilation. Final output is staged in the isolated attempt directory and moved only after the renderer returns a non-empty file. Existing outputs are protected unless overwrite was explicitly allowed on initial creation.

### Desktop workspace

The Tkinter app provides project create/open, source import, source manifest listing, Production JSON editor and validation, and a child-process render workspace connected to `run-production`. It displays structured job events and captures the generated job UUID for retry. The UI uses argv lists and `shell=False`; it does not set approval flags or execute AI code. The desktop GUI remains a local operator application, not a web deployment.

### Explicit limitations

- Manual model execution and human review remain separate; no LLM network call is introduced.
- Resume restarts a failed/interrupted render in a new attempt rather than resuming at a Blender frame boundary.
- The UI does not yet provide a visual timeline/storyboard canvas, 3D viewport, waveform editor or full scene authoring controls.
- Real Blender/FFmpeg runtime, physical GUI interaction, live Gemini TTS, listening and visual acceptance still require workstation/operator evidence.


### Manual LLM and audio operator controls — 2026-12-25

The project workspace exposes the existing local agent-prepare, agent-import and agent-decide commands through explicit UI controls. The prompt is saved to the project and opened manually in Kilo Code/VS Code by the operator. The UI never invokes a model provider or auto-approves imported output.

The render workspace also exposes gemini-narrate using an optional operator-selected local environment file. Credential selection remains random per generation, fixed for the job, and secret values are not shown. Generated WAV provenance is retained with approval_status NOT_APPROVED. The UI may open the WAV in the operating system player; listening review and approval remain human gates.
