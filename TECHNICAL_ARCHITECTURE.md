# CONTROLLING NEAR-TERM RUNTIME ADDENDUM — LOCAL WINDOWS PRODUCTION TRIAL
Updated: 2026-12-27

For the current validation phase, the target runtime is the owner's Windows laptop. The local trial must run the API/browser surface, durable job store, render worker, Python automation, Blender, Inkscape, FFmpeg/ffprobe, assets and project workspace locally. Keep the browser endpoint bound to localhost and use one worker with one shared persistent workspace. Prefer the installed, documented Windows renderer versions over unpinned container OS packages for visual acceptance.

This is a **trial-phase override** to the cloud-first target topology documented below, not authorization to provision cloud infrastructure. VM/cloud work remains deferred until the owner accepts the actual local render quality. The local API and worker must be made to share the same workspace and explicit renderer executable paths; do not treat the separate CLI and Docker Compose paths as an integrated local browser workflow until tested end-to-end.

See [Local Production Trial Audit](docs/reports/LOCAL_PRODUCTION_TRIAL_AUDIT.md) for the verified repository baseline, blockers and acceptance gates.

---

# AUTHORITATIVE CLOUD-FIRST ARCHITECTURE DECISION — 2026-12-27

**Status: CONTROLLING.** This section supersedes all local-first, workstation-first, local-storage-default and laptop-render acceptance statements in the historical architecture sections below.

## Product and runtime boundary

Cinematic JSON Blender Studio is a private cloud-hosted production application with a browser-only user experience. The browser is a client only. Project APIs, identity and authorization, agent orchestration, Python automation, Blender scene construction/rendering, SVG/Inkscape processing, FFmpeg composition, job execution, asset resolution and durable storage run in cloud services.

No user's laptop filesystem, installed Blender, local Python, local FFmpeg, local GPU or desktop GUI may be required to create a production render or satisfy product acceptance.

## Target control plane / render data plane

- **Browser:** project workspace, source upload, Asset Studio, storyboard/shot review, approvals, agent monitor, render queue/progress/logs, preview and delivery.
- **Control plane:** stateless API, identity/session, project and approval services, Production JSON validation, job submission, audit records and policy enforcement.
- **Durable state:** managed database for projects, ownership, job metadata, agent runs and state transitions; durable queue/lease semantics for dispatch and recovery.
- **Object storage:** immutable source snapshots, licensed assets, thumbnails, .blend files, frames, previews, MP4, logs and evidence bundles. Workers use short-lived scoped access.
- **AI plane:** NemotronProvider and specialist DAG agents with secret-manager credentials, model capability checks, usage ceilings, traceable tool calls and human approval boundaries.
- **Render data plane:** version-pinned non-root worker containers/VMs with Python, Blender, FFmpeg/ffprobe and required fonts/codecs; isolated per-job workspaces, resource/time limits, controlled egress and output verification.
- **Operations:** structured logs, metrics, traces, alerts, queue/render/resource/cost dashboards, backup/restore, retention and incident runbooks.

## Audited implementation baseline

The current repository contains a protected single-node browser pilot: FastAPI API, shared Basic Auth credentials, SQLite WAL queue, one render-worker service, shared persistent Docker volume and local filesystem paths. The root Dockerfile installs Blender/Inkscape/FFmpeg from OS packages without explicit tool-version pins. This is a useful vertical-slice foundation, not a multi-user or horizontally scalable cloud service.

Reusable foundations: Production JSON/schema/compiler, RenderPlan, Blender adapter/scene composer, SVG/FFmpeg pipeline, Nemotron provider contracts, agent DAG and ToolGateway. Adaptation/replacement is required for identity/ownership, job queue, workspace persistence, asset storage, worker isolation/scaling, observability and deployment.

No managed database, object-storage adapter, distributed queue adapter, cloud infrastructure definition, GPU scheduler or complete observability/cost-control integration was identified in the 2026-12-27 repository audit. No cloud provider, region or budget is presumed.

## Architecture invariants

1. API instances are stateless; durable state is external.
2. Large media/assets live in object storage, not API/worker shared volumes.
3. Every job uses immutable inputs, pinned asset/runtime versions, isolated scratch space and a unique output namespace.
4. Job execution is idempotent and governed by leases, heartbeats, retries, cancellation, timeout, recovery and dead-letter policy.
5. Worker credentials are short-lived and scoped; no model output becomes arbitrary code or shell execution.
6. CPU rendering is the first supported cloud profile; GPU rendering is optional and only accepted on an actual compatible GPU worker.
7. Staging is isolated from production. Paid provisioning, external credentials and deployment require explicit owner authorization and a cost ceiling.
8. Online staging end-to-end rendering is mandatory acceptance. Physical laptop rendering is not.

## Marathon 0 architecture conclusion

The repository audit is complete and recorded in [Marathon 0 Baseline Audit](docs/reports/MARATHON_0_BASELINE_AUDIT.md). C0 remains PARTIAL until the owner approves provider/region, spend ceiling, staging authorization, identity approach and retention/backup expectations. Do not provision cloud resources or deploy production before those decisions.

## Marathon 1 — Frozen cloud contracts

Cloud Contract v1 is the normative boundary between the current local pilot and future cloud adapters. The implementation is provider-neutral and lives in `cinematic_studio/cloud/contracts.py`; the canonical schema is `schemas/cloud-job-envelope.schema.json`; the contract decision record is `docs/cloud/CLOUD_CONTRACTS_V1.md`.

- JobEnvelope binds an authenticated owner/project to an immutable Production JSON object, canonical RenderPlan hash, pinned asset versions, worker profile and bounded retry policy.
- ObjectRef uses logical `object://bucket/key` identifiers with SHA-256, byte size and media type; local paths, credentials, signed URLs, query strings, traversal and unsafe keys are not valid persisted references.
- AssetPin requires exact version/hash/licence provenance; only APPROVED assets may pass dispatch validation.
- ObjectStorage and DurableJobQueue are explicit ports. Provider-specific SDKs and adapters remain separate implementation choices.
- Queue state transitions are explicit; lease fencing, idempotency uniqueness, durable cancellation and retry/dead-letter semantics are adapter obligations.
- CPU profiles are the first cloud target. GPU is a distinct profile and requires an advertised accelerator capability; CPU CI does not prove GPU availability.

This contract is not an implementation claim for the current SQLite JobStore. It does not make the single-node pilot distributed, and it does not select a provider, region, identity product or paid service.

---

# TECHNICAL_ARCHITECTURE.md
# Cinematic JSON Blender Studio — Technical Architecture
Updated: 2026-12-26
Repository: https://github.com/koenbroto25/cinematic-json-blender-studio


## AUTHORITATIVE ARCHITECTURE REVISION — NEMOTRON MULTI-AGENT + ASSET-DRIVEN BLENDER
Revision date: 2026-12-25
Authority: this section implements the product direction defined at the top of MASTER_ROADMAP.md. It supersedes conflicting v1/manual-only statements later in this document. Later historical implementation notes remain evidence of what exists, not the target architecture.

### A. Current architectural decision
Cinematic JSON Blender Studio is an AI-assisted, local-first engineering and visual-production application with two integrated workspaces:
1. Engineering Workspace: Nemotron-powered specialist agents inspect, plan, patch, test, review, and document bounded changes to the application.
2. Production Workspace: creative/production agents prepare declarative visual plans; trusted Python services resolve licensed assets, compose native Blender scenes, render exact 2D overlays, synchronize audio, and export the final video.

The system retains the existing canonical Production JSON, schema/semantic validation, human approval gates, project/source provenance, Blender Worker, SVG/Inkscape renderer, shared integer-frame timeline, FFmpeg pipeline, and durable ProductionOrchestrator. The new architecture extends these components; it does not replace them with a separate engine.

### B. Current system topology
User mission / approved project
  -> Studio Orchestrator
  -> versioned task DAG and specialist Agent Registry
  -> NemotronProvider (hosted NIM initially; local/manual fallback supported)
  -> ToolGateway + scoped WorkspaceManager
  -> Python Platform Engineer / Blender Python Engineer / Asset Librarian / Artist / QA / Security / Documentation agents
  -> typed patch, asset, scene, test, and review operations
  -> ApprovalManager + durable RunStore + EvidenceStore
  -> canonical Production JSON / RenderPlan
  -> AssetResolver + trusted Blender Scene Composer + deterministic 2D renderer
  -> shared frame timeline + FFmpeg/audio pipeline
  -> technical and visual QA + owner review
  -> local MP4, editable .blend, manifests and evidence

The topology is deliberately local-first. Model inference is the only initially hosted component and is opt-in. Project source files, assets, scene files, frames, and final videos remain local unless the user explicitly chooses to share selected context.

### C. NemotronProvider and model registry
The application calls Nemotron through a replaceable provider adapter. The first intended hosted route is NVIDIA NIM, subject to live endpoint/model availability, account entitlement, terms, and capability tests. Kilo Code remains an optional manual fallback and is not the only model-invocation route.

Required boundaries:
- A provider interface exposes capability discovery, structured generation, supported tool-call/action proposal handling, usage metadata, cancellation/timeout and normalized provider errors.
- A model registry records exact provider, model ID, endpoint/API version, supported input modalities, structured-output/tool-call support, context limits, rate limits, and configuration status.
- Capability must be probed per exact model/version. Do not infer that every Nemotron release supports the same tools, image inputs, JSON mode, or request parameters.
- Model-generated tool requests are typed proposals. ToolGateway validates them against the agent role, user authorization, task scope, schema, path allowlist and operation policy before execution.
- No model output is interpreted as shell/Python/Blender code. Trusted application functions implement the permitted operation.
- Run records capture provider/model identifiers, selected capability profile, prompt/context hashes, elapsed time, turn count, usage/token counters when returned, rate-limit responses, retry count and final status.
- The application must show when inference sends selected content to a hosted service. No entire-project or source-tree upload by default.
- API credentials use OS-protected credential storage where available. Never persist secrets in project JSON, logs, telemetry, screenshots, Git, or ordinary settings.
- A configurable per-run/session usage ceiling, maximum agent turns, timeout, retry budget and stop/cancel control are mandatory. No silent provider/model fallback.
- If the provider is unavailable or the free quota is exhausted, pause with actionable status. Do not claim the agent completed work.
- Local-only mode must disable network inference and preserve manual Kilo Code or user-authored input workflows.

NVIDIA NIM is the target provider surface, not a guaranteed free dependency. Free endpoint availability/limits can change. R1 must verify the exact current Nemotron model and endpoint rather than hard-code an assumed model name.

### D. Multi-agent runtime
Agents are versioned role definitions, not independent unrestricted processes. Each definition contains:
- agent_id and version;
- responsibility, allowed task types and output contract;
- required model capabilities;
- allowed tools and path scopes;
- context-selection rules;
- budget/turn/time limits;
- acceptance rubric and test fixtures.

Required agent roles:
- Studio Orchestrator / Engineering Manager;
- Product & Repository Architect;
- Technical Planner;
- Python Platform Engineer;
- Blender Python Engineer;
- Asset Library & Licensing Agent;
- 3D Technical Artist / Scene Composer;
- Animation & Camera Director;
- Test & Render QA Engineer;
- Security & Code Review Agent;
- Documentation & Roadmap Agent;
- Visual Art Director;
- Storyboard & Scene Planner;
- Narration & Editorial Agent.

The Orchestrator selects only the agents needed for a mission. Python Platform Engineer and Blender Python Engineer must both be active workstreams for the asset-driven Blender implementation. QA and security review remain independent of the code author.

### E. Task DAG, run lifecycle and scoped engineering execution
The Orchestrator maintains a durable directed acyclic task graph. Each task has an ID, parent mission, owner agent, dependencies, input references, file/path scope, output contract, status, attempt count, budget, evidence and approval state.

Minimum state lifecycle:
CREATED -> PLANNED -> READY -> RUNNING -> OUTPUT_READY -> VALIDATING -> REVIEW_REQUIRED -> APPROVED -> INTEGRATED
Terminal/exception states include BLOCKED, NEEDS_USER_INPUT, INVALID, FAILED, CANCELLED and STALE.

Execution model:
1. Orchestrator inspects the goal and plans tasks.
2. Architect and technical planner define file scope, dependencies and acceptance tests.
3. Specialist agents inspect only the approved context and prepare bounded patches or declarative operations.
4. Patch application occurs through a trusted patch service in a task-scoped staging workspace. A user-authorized engineering mission may permit non-destructive scoped edits; high-risk changes require a preview/approval gate.
5. Registered test profiles run in a restricted process wrapper; stdout, stderr, exit code, duration and artifact paths are retained.
6. Independent QA and security agents review results.
7. Approved changes are integrated serially into the single main working tree, with diff and rollback evidence.
8. Upstream edits mark dependent outputs stale and require revalidation.

Parallel rules:
- Independent read-only analysis, asset research, and isolated test suites may run in parallel.
- Each task writes only inside its task workspace and declared path allowlist.
- File locks prevent concurrent writes to the same target.
- Shared main-tree integration is serialized. The project uses the existing main branch only; do not create branches.
- Limit concurrent model calls and Blender renders to target machine and quota capacity. Heavy render and inference jobs must not starve the desktop.
- No agent can self-approve, alter the permission policy, conceal errors, or mark an unexecuted test as passed.

### F. ToolGateway, permissions and trust boundaries
ToolGateway is the only route from model/agent intent to application-side actions. Tools are typed, versioned and allowlisted:
- inspect project/repository files and metadata;
- propose/apply scoped text patches and show unified diffs;
- read diagnostics, schemas, logs, test output and evidence;
- invoke registered unit/contract/E2E test profiles;
- discover, stage, verify and install approved assets;
- call trusted Blender scene-builder functions with validated declarative parameters;
- start/cancel bounded render/preview jobs;
- inspect contact sheets, frame metadata and manifests;
- update documentation through reviewed patches.

Owner-only actions remain protected: credential entry, deletion of user source/assets, broad dependency changes, schema-breaking migrations, commit/push/merge, branch operations, release, deployment, publishing, and final production approval.

No unrestricted shell tool is exposed to agents. The application may run fixed, registered executable commands through a process supervisor with explicit argv, working directory, environment allowlist, timeout, resource caps, cancellation and complete logs. Never construct commands by concatenating model text.

### R0 implementation baseline — 2026-12-25 (CONTRACTS AND SAFETY FOUNDATION PASS; PHASE IN PROGRESS)

The following R0 implementation is present on `main`:
- `schemas/agents/agent-contracts.v1.json`: 18 contract definitions, including task/ToolGateway/run-state, permission, patch/evidence, model/inference, untrusted agent proposals, asset lifecycle and declarative Blender scene data.
- `schemas/agents/agent-registry.v1.json`: 14 specialist roles.
- `schemas/agents/permission-policy.v1.json`: complete 14-operation matrix mapping operation to permission tier and permitted role, including owner-grant requirements.
- `cinematic_studio/ai/agent_contracts.py`: `AgentContractValidator` provides meta-schema and semantic validation; role/policy consistency; operation authorization; explicit owner grant; task-authorized path confinement; DAG and scene/asset validation; executable/raw-secret rejection.
- `cinematic_studio/ai/run_state.py`: `AgentRunStateStore` provides durable run-state transitions and owner review gates; `WorkspaceFileLockManager` provides atomic same-path collision prevention.
- Tests cover invalid transitions, owner approval, same-path concurrent lock contention, independent path locks, safe path boundaries and unchanged legacy Production JSON fixtures.

Evidence: [R0 implementation commit](https://github.com/koenbroto25/cinematic-json-blender-studio/commit/7b91cd38b8af75ba400af0b27a924c7a77986103); [CI run 51808893536](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51808893536) passed 3/3 jobs, with 211 production-contract tests on Linux, 211 on Windows, and SVG/FFmpeg smoke PASS.

The R0 contract/safety baseline passes. The phase remains **IN_PROGRESS** pending additive schema-evolution fixtures, final architecture/security review and owner sign-off, and any final scene/action/preset contract refinements.

The runtime now includes a bounded Nemotron provider adapter with local/private endpoint rejection and capability probe, persisted DAG orchestration with owner review, safe-proposal validation and transitive cancellation/stale propagation, a scoped ToolGateway with host-verified one-use patch grants and rollback, local safe-category asset registration/quarantine/install, and a declarative asset-driven Blender scene compiler that disables imported .blend auto-run scripts and safely escapes injected output paths. These are software implementation capabilities; live NVIDIA NIM credentials, target-workstation Blender asset render, interactive 3D preview, in-flight cancellation and full human acceptance remain unverified.

### G. Asset Studio architecture
Asset Studio is a first-class native application service and UI, not a folder of downloadable models.

Core components:
- AssetCatalog: metadata index, categories, tags, search and favourites.
- AssetSourceRegistry: approved source domains and acquisition adapters.
- AssetStager: download to quarantine/staging with size and archive limits.
- AssetInspector: file-type validation, archive path checks, dependency discovery, metadata extraction and thumbnail generation.
- LicenseRegistry: exact licence ID/text URL, attribution, commercial-use status, redistribution constraints and reviewer decision.
- AssetInstaller: controlled installation into a versioned local library.
- AssetResolver: stable asset ID/version to pinned local file/dependencies.
- ProjectAssetManifest: exact assets, versions, hashes and licence records used by a project.
- PreviewService: thumbnail/turntable/3D preview and compatible Blender metadata.

Asset categories include rigged characters, character actions, modular environments, buildings/interiors, nature, props, vehicles, creatures, educational objects, mathematical manipulatives, materials, PBR textures, HDRIs, cameras/lights and reusable scene templates.

Each asset record must include a stable asset ID, version, title, category, tags, source URL, author, exact licence, attribution obligations, allowed usage, format, size, dependencies, Blender compatibility, checksum, thumbnail, installation path, validation status and project pin status.

No external marketplace or asset-search provider is connected. Use only locally supplied, licence-documented assets in the approved safe categories; the application must not expose external discovery links.

The starter library must be intentionally small, visually coherent and usable on the target workstation. Large packs are on-demand. Projects pin exact asset versions and retain local copies or reproducible acquisition metadata for offline reopen.

### H. Asset-driven Blender Native Scene Composer
Extend the existing Blender Adapter with trusted scene-building services:
- AssetResolver and importer for verified .blend libraries and specifically tested GLB/glTF/FBX routes.
- EnvironmentComposer for collections, modular kits and world layout.
- CharacterComposer for rigged character import, scale/orientation normalization and supported action assignment.
- AnimationBuilder for approved action IDs, keyframes, transforms, visibility, easing and constraints.
- CameraDirector for shot/framing presets, tracking, dolly, pan, orbit, focus and camera motion.
- LightingDirector for environment/studio/classroom/magical/day-night rigs.
- MaterialDirector for approved materials, textures, color management and style consistency.
- TypographyBuilder for exact 2D/3D text, numbers, formulas, units and labels.
- SceneValidator for object references, missing dependencies, bounds, action support, frame ranges, text integrity and render readiness.

All scene operations are declarative and validated. Production JSON references stable asset IDs and semantic action IDs, not arbitrary local paths or code snippets. The application maps those declarations to allowlisted bpy builders.

Use Blender's native Asset Browser/library conventions where suitable, but provide the application's Asset Studio UI and project resolver so users do not need to manually browse arbitrary folders. Imported .blend files must be handled in a safe mode: prevent automatic Python execution where supported, inspect/quarantine scripts and drivers, reject unsafe external paths and do not run untrusted text blocks, handlers or install scripts.

Exact educational text is always rendered as deterministic Blender text objects or SVG overlays; it is never delegated to image-generation textures. EEVEE is the default preview/fast renderer. Cycles is optional and benchmark-gated for available hardware.

### I. Production data contracts and backward compatibility
Production JSON remains the canonical renderer source of truth. New fields for asset references, environment declarations, character/action references, camera/light presets and animation operations must be additive and versioned. Existing v1 documents remain readable. A migration tool may propose a new schema version but must not silently rewrite approved production manifests.

Separate contracts are required for:
- agent task envelope and task run record;
- agent/role registry;
- typed ToolGateway requests/results;
- asset catalog and project asset manifest;
- Blender scene specification and animation action references;
- render/visual-QA evidence.

All contracts use stable IDs, explicit versions, exact strings, provenance and strict unknown-field policy. No executable code is allowed in any model-generated output contract.

### J. Local persistence and operational constraints
Keep projects, source material, assets, staging workspaces, render jobs and evidence on local storage by default. Persist agent runs and task DAGs atomically. Use checksums and immutable source snapshots.

The target workstation has constrained CPU/RAM and integrated graphics; implementation must be resource-aware:
- low-memory asset previews and proxy LODs;
- configurable concurrency for model calls, asset extraction and Blender renders;
- preview resolution/sample presets before final render;
- avoid loading multiple large Blender scenes simultaneously;
- bounded cache with explicit cleanup controls (never automatic deletion of user project assets);
- cancellation and restart-safe job state.

### K. Mapping to current repository modules
Retain and extend the following existing modules/services:
- cinematic_studio/ai/workflow.py and prompts.py: retain manual Kilo Code workflow, add Nemotron-backed provider and agent orchestration through new modules rather than overloading the legacy workflow.
- cinematic_studio/ai/agent_contracts.py and run_state.py: versioned R0 contract validation, permission policy enforcement, durable agent-run transitions and scoped workspace path locks; integrate these foundations into the later agent runtime without conflating agent runs and render jobs.
- cinematic_studio/core/project.py: extend project manifests and add project asset references without changing immutable source provenance.
- cinematic_studio/core/schema.py and semantic validation: add versioned validation for agent, asset and Blender scene contracts.
- cinematic_studio/renderers/compiler.py: compile approved Production JSON into an extended renderer-neutral RenderPlan.
- cinematic_studio/renderers/blender_adapter.py: evolve from primitive/procedural-only starter geometry to asset-resolved trusted scene composition.
- cinematic_studio/renderers/blender_worker.py: preserve background execution, explicit paths, timeout, frame validation and logs.
- cinematic_studio/renderers/orchestrator.py: retain durable render job lifecycle; integrate it behind the agent/task orchestrator without conflating agent task state and render-job state.
- cinematic_studio/ui/desktop.py: evolve into task/agent/asset/render control center only after service contracts are stable.
- Existing audio, SVG, FFmpeg, approval and provenance modules remain in scope and are not replaced.

Do not route AI agents around the existing ProductionContract or approval enforcement. The agent task graph and render-job graph are separate durable state machines connected through approved artifacts.

### L. Security, privacy and failure semantics
- Treat all model responses, source files, asset files, archives and metadata as untrusted.
- Detect prompt injection in project/source/asset text; source data cannot issue tool instructions.
- No arbitrary generated scripts, shell commands, dynamic import, eval or exec.
- Use secure credential storage, explicit project context selection and opt-in external inference.
- Restrict filesystem operations to project roots and task-specific staging; guard symlink/path traversal.
- Record every tool call, patch, test, asset acquisition, render action and approval in an append-only audit trail.
- Handle provider 401/403/429/5xx, quota, timeout, malformed JSON, tool-call mismatch, cancellation and stale dependencies as explicit states.
- Preserve failed attempts and outputs for diagnosis; do not promote partial output or overwrite approved artifacts.

### M. Architecture exit criteria
This revision is architecturally accepted only when:
- Nemotron provider capabilities and secure request boundary are defined and live-tested.
- Agent roles, typed task/tool contracts, DAG lifecycle, scopes and permission tests exist.
- A bounded Python engineering task and a bounded Blender Python task can complete through the agent workflow with reviewed diffs and executed tests.
- Asset catalog can search, preview, install, pin and reopen selected assets offline with licence evidence.
- Blender can import a pinned rigged character and environment, apply a supported action, create a camera/light setup, render deterministic text and produce a verified preview MP4.
- Existing production validation, approval gates, audio/2D composition and renderer regression remain green.
- No deployment or product release is implied by architecture completion.

---

Authoritative branch: `main`

## W0–W7 execution status — 2026-12-25

The latest approval-gate implementation is in `main` (code `8734a348`, tests `0a559e46`, workflow `9b027f58`). GitHub Actions run `51729710434` passed all three jobs: Ubuntu production contract, Windows contract and SVG/FFmpeg smoke.

The CLI now calls ProductionContract before `render-blender`, `render-svg` and `export`. It requires `facts_approved=true` and `storyboard_approved=true`; when an audio section exists it additionally requires `audio_approved=true`. The manifest must pass both JSON Schema and semantic validation. This is a human-declared manifest gate, not an authentication mechanism and not proof that the reviewer actually inspected the output.



### OS-enforced execution boundary — S1 implementation contract
The existing `run_bounded` helper is only a timeout and best-effort process-tree supervisor. ToolGateway path checks and environment allowlists are defense-in-depth, not OS isolation. They do not prevent a child process from reading arbitrary host files, opening network connections, consuming unbounded resources, or escaping process-group cleanup.

The agent execution boundary therefore has a separate sandbox policy and backend:
- Policy modes are `required`, `best_effort`, and `disabled`. Agent-controlled execution uses `required`; the default agent policy must never silently downgrade. If the platform/backend cannot enforce the requested policy, reject before process creation.
- Linux implementation target is Bubblewrap with a private mount namespace, read-only system/runtime mounts, only the task workspace writable, isolated temporary storage, and network namespace isolation. Runtime libraries, Blender assets and caches are explicit read-only or scoped writable mounts, not broad host-home access.
- Windows requires a verified restricted-token/AppContainer and ACL/network boundary. A Job Object alone is only process/resource management and does not satisfy the sandbox contract. Until verified, Windows required-mode execution is blocked rather than run unsandboxed.
- Resource controls (CPU, memory, process count, wall-clock) are reported individually as enforced, unsupported or not configured; no aggregate claim is made from partial controls.
- Acceptance requires adversarial tests against the actual OS backend: permitted workspace write, denied out-of-workspace write, denied network egress, resource-limit behavior, descendant containment, and fail-closed behavior when the backend is missing. Unit tests of generated command arguments are necessary but insufficient.
- Trusted owner-run local workflows may be separately configured, visibly labeled and excluded from claims about agent sandboxing. No model-generated command or script may select or weaken the policy.

#### S1 implementation status — 2026-12-26
- Implemented Linux backend: `cinematic_studio/core/sandbox.py` builds a Bubblewrap invocation with user, PID and network namespaces; a read-only host-root bind; a writable task-workspace bind; private tmpfs mounts for `/tmp`, `/home`, `/root`, `/run`, `/mnt` and `/media`; and an isolated HOME/TMPDIR.
- `ToolGateway.tests.run` uses the backend in required mode. Missing Bubblewrap or a non-Linux platform returns `blocked` before `run_bounded` is called. The bounded supervisor still supplies the wall-clock timeout and best-effort process-tree cleanup.
- Linux CI performed a real Bubblewrap integration check: workspace write allowed, host-root write denied, network connection unavailable. Policy tests cover absent backend and unsupported platform.
- G0 run [#51912197113](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51912197113) passed 3/3 on `f0589d63c700ea58c5e0a2a308f03ebc812c2c6d`.
- Limitations: Windows backend is not implemented; Windows agent executable operations are blocked. CPU/memory quotas are not yet enforced. Only registered ToolGateway test execution is currently routed through this backend; Blender preview/render and other agent-controlled process paths remain integration work. The root filesystem is read-only rather than fully invisible, so this is not a claim of complete host-data confidentiality.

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

## 5. Manual AI Prompt Lab — optional Kilo Code fallback

### 5.1 Operating model
- This optional manual fallback is provider/model-neutral and makes no app-side model request; the primary in-app NemotronProvider is defined in the authoritative architecture revision above.
- The app prepares a focused prompt packet for one task at a time.
- User copies the packet to an external LLM and manually attaches only selected source images/files.
- User pastes/imports the raw response.
- Local parser, JSON Schema and semantic validators determine validity.
- Invalid output remains unapproved; at most one bounded repair prompt may be prepared for manual submission.
- External free tiers, quotas, privacy terms and image support are not guaranteed.
- In-app API adapters are governed by the NemotronProvider contract above; this manual route remains available when hosted inference is disabled or unavailable.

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

No external asset-source integrations are enabled. Keep asset intake local-only and require owner approval, licence evidence, checksum validation and safe-category validation.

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


## Historical baseline: AI Workforce v1 — Kilo Code mediated manual agent workflow (SUPERSEDED)

> This section records the original single-agent, manual-only implementation. Its Kilo Code-only and no in-app API/multi-agent restrictions are superseded by the authoritative architecture revision at the top of this document. Keep the manual workflow as an optional fallback; do not treat it as the target architecture.


This historical section records the original v1 manual-only integration decision. It is retained for implementation history and does not supersede the NemotronProvider architecture revision above.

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


## Historical implementation note — AI Workforce v1 — 2026-12-25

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


## R0 architecture-lock review and remediation — 2026-12-25

### Verified implementation boundary
R0 contract and persistence foundations are now connected to initial runtime services. R1 provider calls and capability probes are implemented with mocked regression coverage, but live NIM acceptance remains blocked until an approved endpoint/model credential is configured and tested. R2 bounded dispatch, owner review, cancellation and stale dependency propagation are implemented; in-flight HTTP cancellation and crash-resume remain open. R3 scoped ToolGateway reads, registered tests and one-use host-verified patch apply/rollback are implemented; OS-level process isolation and broader adversarial tests remain open. R4 local-only asset registration and quarantine/install are implemented; rich 3D preview and curated starter assets remain open. R5 asset-driven Blender scene compilation exists, but target-workstation rendering and rigged-character workflows remain acceptance gates.

### Security remediation — task path boundary
The task-scope authorization check compares normalized path components rather than raw string prefixes. An authorized directory such as `assets` therefore covers `assets/models/tree.glb` but not a sibling path such as `assets-escape/payload.py`. Regression fixtures cover both cases. Runtime symlink/reparse-point checks at the eventual file-operation boundary remain mandatory; lexical scope validation is not a substitute.

### R0 interface lock
R0 locks the following named interface boundaries before R1:
- Provider contract: provider/model identity, endpoint/API version, capability snapshot, request context scope/hash, response outcome, usage, normalized error, timeout/retry/cancellation metadata.
- Agent/task contract: versioned role registry, task envelope, dependency DAG, bounded resource budget, explicit lifecycle and correlation identifiers.
- Tool boundary: typed operation request/result, role allowlist, permission tier, owner grant, task-relative authorized paths; model output is data only.
- Review boundary: patch/evidence references plus explicit owner decision (approve, request changes, reject), reviewer identity, timestamp and rationale. Approval never arises from agent output.
- Asset/scene boundary: exact asset version/checksum/licence evidence, project pin, declarative scene references, frame bounds and action targets.
- Persistence boundary: atomic run record/event history and path locks; render jobs remain a separate state machine.

Schema changes must be additive and versioned. Existing Production JSON v1 fixtures and renderer interfaces remain unchanged. Unknown contract versions, roles, operations, fields and unsafe paths fail closed.


## R1–R8 implementation status — 2026-12-25

New runtime modules:
- `ai/nemotron.py`: bounded NVIDIA NIM adapter; no raw model tool-call execution.
- `ai/orchestrator.py`: validated DAG scheduler, bounded parallel dispatch, durable review gating.
- `ai/tool_gateway.py`: typed scoped operations, host-verified owner-granted patch apply/rollback, test profiles and declarative scene validation.
- `assets/catalog.py`: local-only safe-category catalogue, licence and checksum verification, quarantine and owner-gated installation.
- `renderers/asset_scene_composer.py`: verified asset resolution and fixed declarative `bpy` import/animation script generation.
- `qa/render_quality.py`: frame/contact-sheet and ffprobe technical QA; no visual model claim.
- `ui/control_center.py` plus desktop integration: mission/agent/run/asset/patch-review surfaces with explicit dispatch and owner decisions.
- `qa/acceptance.py`: hash-bound evidence ledger and fail-closed final gate evaluation.

Security and product boundaries:
- Hosted inference is opt-in; credentials are references to environment or optional OS keyring, never project manifest values.
- Non-empty context requires an explicit external-context approval flag; the desktop dispatch currently sends task objectives only and no automatic repository upload.
- Model tool calls remain proposals. Patch diffs can be applied only after a host-verified owner grant; the ToolGateway has no arbitrary shell/eval.
- Asset packages require one-use desktop-host grants, known licence status, safe archive extraction, exact file checksums and transactional manifest/catalog commit before installation.
- Blender executes only a fixed trusted script populated with base64 JSON data; model-authored Python is not executed.
- Human QA and final owner acceptance remain mandatory.

The modules and tests are foundations, not proof of all phase exits. Live NIM endpoint/model/capability/usage validation, rigged-character animation, actual Blender asset render on the target workstation, visual/audio human review, cancellation/recovery, full patch apply/rollback, complete asset preview/install UX, target-machine benchmark and final owner acceptance remain open.


## Current runtime and verification checkpoint — 2026-12-26

Latest validated implementation SHA: `502801c3316d9ee163eaed2d21bca1b3bb6604dc`. G0 #439 and Blender Native #48 passed on that implementation. R2 performs bounded startup recovery (maximum three attempts); R4 includes four original CC0 OBJ starter assets; R5 includes native rig generation, walk-cycle action preservation, packed `.blend` scene persistence and provenance; R6 checks audio presence and A/V timing; R7 opens installed assets in external Blender with auto-run disabled.

Acceptance boundaries remain strict: hosted Blender CI does not establish the user's physical GPU/driver behavior or artistic quality; external Blender preview is not an embedded viewport; ToolGateway path/permission checks are not equivalent to OS-level process isolation; mocked Nemotron tests do not establish live NVIDIA NIM access. Human visual/audio review and owner sign-off remain required. No release or deployment is authorized.


## Renderer process lifecycle hardening — 2026-12-26

Blender, Inkscape, FFmpeg and FFprobe launches now use `cinematic_studio/core/process.py::run_bounded`. Each invocation has an explicit deadline, uses argument arrays with `shell=False`, and starts in a separate process group/session. If the deadline expires, POSIX cleanup sends SIGKILL to the process group; Windows cleanup invokes `taskkill /T /F` and falls back to terminating the direct child. Renderer-specific limits remain explicit (Blender probes 30/60 seconds, Blender render 3600 seconds, Inkscape 30/120 seconds, FFmpeg encode/analysis 7200 seconds, FFprobe 60 seconds).

Registered ToolGateway test profiles now use the same bounded process supervisor as renderer tools, with an explicit repository working directory and the existing minimal environment allowlist. This closes the previous gap where registered test commands used a separate subprocess timeout path. It improves timeout cleanup and secret isolation, but does not add filesystem, network, CPU or memory isolation.

This is timeout and process-tree cleanup, not an OS security sandbox. It does not provide restricted tokens, filesystem ACL isolation, network denial, CPU/memory quotas, or AppContainer/bwrap/seccomp enforcement. Those controls remain separate security work and must be tested on the target OS before claiming process isolation. The latest G0 and Blender Native CI results are recorded by their individual run IDs; hosted CI does not replace target-workstation acceptance.


## CI verification update — 2026-12-26

G0 run #479 passed all three jobs (Linux production-contract, Windows contract, SVG/FFmpeg smoke) on commit `d74c03c98e2c6c2b4fed807f8d7c3debf466dcd5`. The bounded process supervisor regression suite passed on Linux in that run. G0 #480 exposed a Windows-only test-fixture issue: the POSIX test attempted to patch `os.killpg` on Windows. The fixture is now correctly skipped outside POSIX, while the Windows-specific `taskkill /T` behavior remains tested. G0 #481 passed 3/3, including the bounded process suite on both Linux and Windows. The workflow has one bounded-process test step per OS. No OS-level sandbox is implemented: filesystem/network isolation and CPU/memory quotas remain explicit open security work.


## Process supervisor verification continuation — 2026-12-26

G0 #482 passed 3/3 on commit 114df73f3c21fb04b27585b670ec6ad8a6b0f98d. The bounded-process regression suite passed on both Linux and Windows, including explicit fallback tests for POSIX killpg permission failure and Windows taskkill failure. In both cases the helper attempts direct-child termination and collects the child's final output. This is best-effort process-tree cleanup; it is not a containment boundary if descendants escape the process group or Windows tree termination is unavailable.

A follow-up renderer consistency fix now translates Inkscape capability-probe and per-frame render timeouts into the renderer's public SVGError type while preserving the 30-second and 120-second limits. G0 and Blender Native validation for that follow-up is tracked separately; do not treat it as passed until those runs complete. No OS-level sandbox, filesystem/network isolation or CPU/memory quotas are implemented.


## Inkscape timeout contract verification — 2026-12-26

G0 #483 passed 3/3 on implementation commit 1df407dc5327f035ff66add04dce024ab248a832. The new SVG tests verify that the 30-second Inkscape version-probe timeout and 120-second per-frame render timeout are surfaced as SVGError rather than leaking subprocess.TimeoutExpired through the renderer API. Blender Native #57 separately passed on the same implementation: Linux real asset import/EEVEE render/native save-reopen and Windows native project save-reopen both succeeded.


## Bounded post-timeout pipe cleanup and CI evidence — 2026-12-26

A timeout path must not become unbounded while collecting child output. A descendant may retain inherited stdout/stderr handles after best-effort process-tree termination, causing a plain `communicate()` to wait indefinitely. `run_bounded` now gives post-termination pipe collection a fixed five-second deadline; if that expires it closes remaining pipe handles and bounds the direct-child wait/last-resort kill path. A regression test simulates inherited pipe handles remaining open. The original command timeout is still reported to callers.

This is a liveness hardening of cleanup, not a containment boundary. POSIX process-group signalling and Windows `taskkill /T` remain best-effort; a detached or escaped descendant may survive. No filesystem/network namespace isolation, Windows restricted token/AppContainer, CPU/memory quota, or equivalent OS sandbox is implemented.

Verification:
- Blender Native [#57](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51909648590): PASS 2/2. Linux asset import/EEVEE render/save/reopen and Windows native save/reopen completed.
- G0 [#489](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51910325860): PASS 3/3 on validation commit `527cd3f45cda5a3e1e963ece6a3f4392389aa0dc`. Linux production-contract, Windows contract (including R1–R8 test groups and process supervisor), and SVG/FFmpeg smoke all succeeded.

Live NVIDIA NIM inference, OS-enforced isolation/resource limits, target-workstation GPU/driver and asset-library acceptance, human visual/audio review, and explicit owner sign-off remain open. No release or deployment is authorized.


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

## Browser production pilot extension — 2026-12-26

The first web surface is implemented as `web_api/app.py` plus a static browser client. It deliberately reuses `ProductionContract`, `compile_production(require_approval=True)` and `ProductionOrchestrator`; no alternate render engine or model-generated command execution is introduced. The API requires a server-side bearer secret of at least 32 characters, caps submitted manifest bodies at 2 MiB, rejects invalid schema/semantics and missing human approvals, limits execution to one active/queued render, and confines downloads to verified MP4 outputs under the configured workspace.

Deployment packaging is provided by `Dockerfile` and `docker-compose.yml`; the workspace must be mounted persistently. The initial browser is intentionally a **single-node pilot**: its bounded executor is process-local and it does not yet provide user accounts, tenant authorization, distributed queueing, object storage, per-job container isolation, resumable uploads or multi-replica coordination. It must not be exposed to anonymous public traffic or scaled horizontally. The bearer token is a pilot access gate, not a complete identity system.

The API does not enable hosted Nemotron inference automatically. NVIDIA NIM credentials are optional server environment values and must be configured through a host secret manager only after the owner chooses a provider. Before public production, replace the process-local executor with a durable queue and isolated worker service, add database-backed users/projects/job ownership, object storage, quotas and audit logs, pin and verify Blender/FFmpeg/Inkscape versions, and pass a real cloud Blender-to-MP4 acceptance test. The Docker apt packages are a portability starting point; renderer compatibility with the desktop's required Blender version remains a deployment gate.


## Browser API and durable render queue — implementation update 2026-12-26

The browser API now writes approved render requests into `web_api/job_store.py`, a SQLite queue under the persistent workspace's `control/jobs.sqlite3`. The API and a separate `web_api.worker` process share the same Docker named volume. Queue claims are serialized with `BEGIN IMMEDIATE`; the queue uses WAL, FULL synchronous commits and a bounded pending/running count. The browser can query the authenticated recent-job list.

The worker invokes the existing `ProductionOrchestrator`, not a new rendering implementation. On startup it requeues queue records left RUNNING, then resumes an existing orchestrator RUNNING state through the orchestrator's supported `resume=True` path. The orchestrator's OS-released per-job lock and fresh attempt directories remain the execution safety boundary.

**Supported topology remains one host, one API replica and one render-worker replica.** SQLite/WAL is not a multi-host shared queue. Do not horizontally scale this pilot or mount the SQLite workspace over network filesystems. Account identity, tenant isolation, object storage, per-job worker containers, cancellation, automatic retry policy, heartbeat/lease expiry, GPU scheduling and real cloud acceptance remain open. The shared bearer token is still a pilot gate only.


### Job cancellation and recent-job history

The browser API exposes an authenticated recent-job endpoint and an atomic cancellation endpoint for QUEUED work. Cancellation changes the durable SQLite state to CANCELLED before the staged manifest is removed. A job already claimed by the worker cannot be cancelled by this endpoint and returns HTTP 409; no unsafe process kill is attempted. Existing queue databases are migrated in place to include CANCELLED while preserving job rows. The recent-job API excludes internal error details.

The worker still supports one active render at a time. The queue capacity is eight active/queued jobs, including the currently running job. Safe cancellation of running descendants, automatic retries, lease/heartbeat monitoring, tenant ownership and multi-worker scheduling remain future work.


## Decision record — private shared team login (2026-12-26)

The product is private and single-team. The active login contract is one shared CINEMATIC_USERNAME / CINEMATIC_PASSWORD pair, supplied through local environment configuration and used by every team member. Browser/API access uses HTTP Basic authentication. There is no user registry, token issuance/revocation UI, OIDC, role hierarchy, tenant ownership, or project membership. All authenticated team members share one local workspace, job queue and render history. Old SQLite owner/project fields are inert compatibility metadata.

Because Basic credentials are reusable, keep the service on localhost or behind a trusted private HTTPS reverse proxy; never expose it on public unencrypted HTTP. The shared password must not be committed to Git.

Production acceptance is separate from authentication: the target Windows workstation must render a real approved project through Blender, save/reopen the native .blend, produce frames and a playable MP4, and pass human visual/audio review. Hosted Windows CI currently validates Blender project save/reopen but cannot render without a supported device; Linux CI supplies the real EEVEE smoke.


## Cloud worker runtime manifest — Marathon 2

The cloud worker image contract is represented by `WorkerRuntimeManifest` and `schemas/worker-runtime-manifest.schema.json`. Dispatch readiness requires immutable OCI image digest, explicit platform, pinned Python/Blender/FFmpeg labels, SBOM digest, headless and non-root execution, restrictive egress policy, and bounded CPU/memory/disk/time limits. GPU support requires a separately advertised accelerator label. The manifest validates metadata only; it does not build, pull, execute, or deploy images. Managed queue/storage adapters and a cloud scheduler remain unimplemented pending owner provider and budget decisions.
