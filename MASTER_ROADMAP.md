# CONTROLLING NEAR-TERM EXECUTION ADDENDUM — WINDOWS LAPTOP VISUAL TRIAL
Updated: 2026-12-27

The owner's latest decision changes the immediate execution order: **move the production trial to the Windows laptop; do not adopt or provision a VM until the owner has reviewed and accepted the rendered visual quality.** This addendum governs near-term work and overrides any roadmap language that makes cloud staging, VM deployment, or browser-only cloud rendering the next required milestone. It does not permanently cancel the longer-term cloud architecture.

Near-term priority is: (1) reconcile local runtime documentation, (2) close Windows Local Production Mode blockers, (3) audit/curate production assets, (4) verify local API + worker + shared workspace, (5) complete a representative full render, and (6) iterate against human visual/audio review. Cloud adapters, VM selection, provisioning and deployment are deferred until explicit owner acceptance and approval.

Evidence and blockers are tracked in [Local Production Trial Audit](docs/reports/LOCAL_PRODUCTION_TRIAL_AUDIT.md). No claim of laptop execution or visual acceptance is valid until supported by actual workstation evidence.

---

# MASTER_ROADMAP.md
# Cinematic JSON Blender Studio — Master Product Roadmap
Updated: 2026-12-27
Repository: https://github.com/koenbroto25/cinematic-json-blender-studio

# AUTHORITATIVE PRODUCT DIRECTION — CLOUD-FIRST / BROWSER-ONLY / SERVER-SIDE RENDERING
Revision: 2026-12-27
Status: CONTROLLING PRODUCT DECISION — supersedes conflicting local-first, laptop-dependent, and workstation-acceptance decisions below.

## 1. Product decision and authority

Cinematic JSON Blender Studio is a **cloud-hosted production application**. Users operate it through a browser. All application services, AI orchestration, Python automation, Blender scene generation/rendering, FFmpeg post-production, job execution, and project/output storage run in cloud infrastructure.

This revision is the highest-priority authority in this roadmap. It supersedes any earlier statement that:
- the product is local-first or workstation-first;
- the user's Windows laptop is the target runtime or a mandatory acceptance environment;
- Blender, Python, Inkscape, or FFmpeg must be installed on the user's laptop;
- final acceptance requires a physical laptop render or local Windows GUI session;
- cloud deployment, cloud workers, managed queue/storage, or online acceptance are out of scope.

Earlier local-first and Windows acceptance sections remain historical implementation records only. Their evidence may be reused for component-level regression, but it does not satisfy the new online end-to-end acceptance gate.

## 2. Product outcome

A user must be able to:
1. Open the studio URL in a modern browser and authenticate.
2. Create/open a production project and import approved source material or Production JSON.
3. Use the Asset Studio to browse approved cloud-managed assets and map them to shots.
4. Invoke bounded Nemotron-powered agents for planning, scene composition, engineering support, and QA when provider credentials/capabilities are configured.
5. Validate and approve a canonical Production JSON / RenderPlan.
6. Submit a render job from the browser and observe queue state, progress, logs, preview, cancellation, retry, and recovery.
7. Have cloud workers run Python and native Blender headlessly, create editable .blend files and rendered frames, then run FFmpeg for final MP4/audio/subtitle composition.
8. Review and play the resulting video in the browser and download authorized outputs.
9. Reopen a project and its artifacts from cloud storage without access to the original laptop or its filesystem.

The laptop is only a browser client. It is not a rendering node, file server, job coordinator, or required development acceptance target.

## 3. Target cloud topology

Separate the **control plane** from the **render data plane**:

- **Browser client:** production workspace, Asset Studio, agent monitor, timeline/shot review, render controls, output review.
- **Web/API control plane:** authentication, project APIs, Production JSON validation, approvals, agent/task orchestration, render-job API, authorization and audit trail.
- **Durable job infrastructure:** managed queue or durable database-backed queue, job leases/heartbeats, idempotency, retries, cancellation, status events and recovery.
- **AI services:** NemotronProvider / NVIDIA NIM (or explicitly configured compatible provider), specialist agent runtime, model capability registry, budget/rate limits and traceable tool calls.
- **Cloud render workers:** version-pinned container/VM images with Python, Blender, FFmpeg/ffprobe and any required font/codec/runtime dependencies. Workers run headlessly and have no dependency on a user's desktop session.
- **Optional GPU worker pool:** GPU-backed nodes for workloads that require or materially benefit from GPU rendering. CPU workers remain a valid supported profile where the selected renderer/settings permit it. Never claim GPU acceptance from a CPU-only runner.
- **Asset and artifact storage:** object storage for source snapshots, licensed assets, thumbnails, scene files, frame sequences, previews, MP4s, logs and evidence bundles; metadata and job state in the application database.
- **Observability and operations:** centralized structured logs, metrics, traces, worker health, queue depth, render duration, resource usage, failure alerts and cost/usage accounting.

Hosting products must be selected by workload capability, not brand familiarity. A frontend/serverless platform may host the browser app and lightweight APIs, but native Blender rendering must run on a persistent/container-capable worker with suitable CPU/RAM/storage and optional GPU. Do not assume a serverless web function is an appropriate Blender render host.

## 4. Cloud architecture principles

- **Browser-only UX:** no local executable, local Python environment, local Blender install, local FFmpeg install, or local environment variables are required for normal product use.
- **Server-side execution:** all consequential production operations execute in authenticated cloud services or isolated workers.
- **Stateless web tier:** project/job state is durable outside individual web instances.
- **Durable worker lifecycle:** lease, heartbeat, idempotency, retry policy, cancellation, timeout, restart recovery, dead-letter handling and output verification are explicit.
- **Isolated jobs:** each render job receives a scoped workspace, immutable input snapshot, resource limits, output namespace and cleanup policy.
- **Version-pinned runtime:** Blender, Python, FFmpeg, fonts, codecs and worker image versions are recorded with every job.
- **Storage separation:** database stores metadata and state; object storage holds large assets and media. Never rely on ephemeral worker disks for durable outputs.
- **Secure asset ingestion:** quarantine, archive/path traversal defenses, file type/size limits, malware scanning where available, checksum, licence/attribution metadata and owner approval.
- **Least privilege:** short-lived worker credentials, scoped object access, secrets manager, network egress policy, non-root containers and no arbitrary shell/code from agent output.
- **Auditable AI:** model/provider/version, prompt/task identifiers, structured outputs, tool calls, budget, approval and result provenance are recorded without logging secrets.
- **Cost control:** queue concurrency, per-job resource/time ceilings, GPU scheduling, storage lifecycle, model usage budgets and operator-visible cost estimates.
- **Portability:** infrastructure and worker images are reproducible and provider-adaptable; avoid coupling core production contracts to one hosting vendor.
- **Data protection:** encryption in transit/at rest, backups, retention policy, access control, deletion semantics and recovery drills are release requirements.

## Current Cloud-First Baseline Audit — 2026-12-27

**Marathon 0 status: COMPLETE (repository baseline audit). C0 phase status: PARTIAL / owner decisions open.**

Baseline SHA: `5498f509358ddf7b5ec9ce7973fb2346f717e0ab`; branch inventory: `main` only. CI on that SHA: G0 #651 PASS 4/4 and Blender Native #111 PASS 2/2 (6/6 jobs total). The runs verify repository contracts, container build and hosted Blender smoke; they do not establish a deployed cloud staging environment.

### Audited implementation state

- **Reusable:** Production JSON/schema/compiler, RenderPlan, Blender adapter/scene composer, SVG/FFmpeg pipeline, Nemotron provider/agent contracts and ToolGateway.
- **Adapt:** FastAPI browser API, static browser pilot, worker lifecycle, Asset Catalog, agent execution and container runtime.
- **Replace for cloud scale:** shared Basic Auth, SQLite single-node queue, shared local filesystem volume and local asset/output paths.
- **Missing from the audited tree:** managed database adapter, object-storage adapter, distributed queue integration, cloud IaC/deployment, scalable isolated worker pool, GPU scheduling, centralized observability and cost controls.

The existing browser pilot is a single-node precursor: one API node, one render worker, SQLite WAL and a shared persistent workspace volume. It is not a multi-user cloud production service. Detailed evidence and P0/P1 blockers are in [Marathon 0 Baseline Audit](docs/reports/MARATHON_0_BASELINE_AUDIT.md).

### Current blocker state

P0 blockers: provider/region/cost approval; cloud database/object storage; distributed queue; identity and ownership enforcement; isolated version-pinned worker runtime; staging deployment path; browser-to-object-store lifecycle.

P1 blockers: cloud Asset Studio, live Nemotron, complete browser UX, observability/cost controls, cloud recovery/security acceptance, CPU/GPU capacity profiles.

No paid cloud provisioning, deployment or production data changes were performed. Product remains **NOT CLOUD-ACCEPTED / NOT RELEASE-READY**.

---

## Marathon 1 — Cloud Contract Sprint — 2026-12-27

**Status: CONTRACT BASELINE IMPLEMENTED.** This sprint freezes the provider-neutral interfaces for W1 control plane, W2 durable queue/worker and W3 object storage. It does not implement cloud adapters or provision infrastructure.

### Contract v1 deliverables

- Python contracts: `cinematic_studio/cloud/contracts.py`.
- JSON Schema: `schemas/cloud-job-envelope.schema.json` (Draft 2020-12).
- Regression tests: `tests/test_cloud_contracts.py`.
- JobEnvelope v1 with canonical UUID, owner/project references, idempotency key, immutable Production JSON reference/hash, RenderPlan hash, pinned assets, worker profile and bounded retry policy.
- ObjectRef and AssetPin with SHA-256, byte size, content type, licence state and path/credential-safe object URI validation.
- ObjectStorage and DurableJobQueue ports; no vendor SDK or adapter is selected.
- Worker capability contract, explicit CPU/GPU profiles, headless requirement and accelerator declaration for GPU workers.
- Job state machine with lease/retry/cancel/dead-letter transitions and terminal-state enforcement.
- Unknown fields and unsupported contract versions fail closed.

### Sprint validation

- Local isolated Python 3.13.5 run: 25/25 cloud-contract tests PASS.
- JSON Schema Draft 2020-12 schema validation and canonical envelope validation PASS.
- Linux and Windows G0 workflow now execute the cloud-contract test suite; final workflow status must be checked on the implementation commit.
- Existing FastAPI/SQLite/worker runtime remains unchanged and is not claimed to satisfy the distributed interfaces.

### Remaining owner gates

C0 remains PARTIAL until cloud provider/region, spend ceiling, staging authorization, identity approach and retention/backup expectations are approved. Provider adapters and actual cloud staging belong to C1/C2 and must not be provisioned implicitly.

See [Cloud Contracts v1](docs/cloud/CLOUD_CONTRACTS_V1.md) for the normative payload, transition rules, port semantics and security boundaries.

---

## 5. Roadmap phases and exit gates

### C0 — Cloud baseline, architecture and inventory
- Audit current repository modules, API, auth, database adapters, job queue, worker, Blender adapter, Asset Studio, agent runtime, storage paths and CI workflows.
- Classify every component as reusable, needs adaptation, missing, or incompatible with cloud operation.
- Define cloud control-plane/data-plane boundaries, supported worker profiles, runtime versions, data flow, threat model, SLO targets and cost envelope.
- Select candidate hosting services only after capability/cost comparison; document any required owner decisions.
- Produce a dependency graph, migration plan from local filesystem semantics to object storage, and risk register.
- **Exit:** architecture decision record, component inventory, cloud data-flow/security model, provider capability matrix and prioritized P0/P1 backlog approved.

### C1 — Cloud application foundation
- Containerize/version the API and background services; externalize configuration and secrets.
- Implement browser-to-API authentication/session handling for the private owner/trusted-team operating model without introducing unnecessary public SaaS tenancy.
- Move project metadata and durable state to the configured database; remove assumptions that API and worker share a local disk.
- Add cloud object-storage adapter for project inputs, asset packages and outputs.
- Implement health/readiness checks, structured logs, migrations and backup/restore procedure.
- **Exit:** isolated staging control plane starts reproducibly; browser can authenticate, create/open a project and persist/retrieve project files through object storage.

### C2 — Durable cloud queue and worker runtime
- Implement durable job submission, idempotency keys, leases, heartbeats, progress events, cancellation, retry boundaries and dead-letter handling.
- Build a version-pinned worker image containing supported Python, Blender, FFmpeg/ffprobe and required system dependencies.
- Workers download immutable job inputs, validate checksums, execute in isolated per-job workspaces, upload outputs/manifests, and clean temporary data.
- Add CPU worker profile first; add GPU profile only after actual provider availability and compatibility are verified.
- Implement concurrency/resource/time limits, worker autoscaling policy and graceful shutdown/requeue.
- **Exit:** staging can execute real Blender + FFmpeg jobs from durable queue; kill/restart fault-injection proves recoverability and no duplicate/corrupt terminal outputs.

### C3 — Cloud asset library and Asset Studio
- Move curated starter assets and approved imports to object storage with catalog metadata, versioning, checksums and licence/source/attribution records.
- Implement browser catalog/search/thumbnail/preview and safe install/reference semantics.
- Ensure worker resolves immutable asset versions from the job manifest; no arbitrary workstation paths.
- Validate asset quarantine, archive expansion limits, file signatures, symlink/path traversal defenses and licence gates.
- **Exit:** browser selects an approved cloud asset, maps it to a shot, and a remote Blender worker imports the exact pinned asset with provenance.

### C4 — Native cloud Blender scene composition
- Port/verify Blender Scene Composer, rig/action import, environment/prop composition, materials, lighting, cameras, animation, exact text and 2D overlays on the worker runtime.
- Maintain deterministic Production JSON → typed RenderPlan → Blender scene build.
- Save editable .blend and render frames to object storage; record Blender version, settings, asset IDs/hashes and scene provenance.
- Support preview and final render profiles with bounded CPU/GPU resource selection.
- **Exit:** representative multi-shot, asset-driven scene produces a reopenable .blend and real rendered frames entirely on cloud workers.

### C5 — Cloud post-production and media delivery
- Run FFmpeg/ffprobe in the cloud worker pipeline for frame-sequence composition, narration/audio, subtitles, transitions and final encoding.
- Validate dimensions, frame rate, duration, codec, audio/subtitle streams and media integrity.
- Publish preview and final MP4 to authorized object storage; expose browser playback and downloads.
- **Exit:** one approved production fixture completes JSON → Blender → frames → FFmpeg → valid MP4 in cloud, and the browser can review/download it.

### C6 — Nemotron multi-agent cloud orchestration
- Implement/verify hosted NemotronProvider, capability probing, secure credentials, model routing, budgets, timeouts and rate-limit handling.
- Run specialist agents for architect/planner, Python engineering, Blender engineering, asset/technical art, storyboard/animation, editorial/audio and QA.
- Enforce typed ToolGateway contracts, least-privilege tools, scoped task workspaces, approval boundaries and traceable runs.
- Keep live provider acceptance separate from mocked contract tests; live tests require configured credentials and explicit owner authorization.
- **Exit:** bounded agent tasks produce schema-valid, reviewable artifacts and can safely initiate approved cloud validation/render jobs without bypassing human approval.

### C7 — Browser-only product workflow and operations
- Complete production workspace: project, source import, brief/JSON, storyboard/shot review, asset mapping, validation/approval, agent activity, render queue/progress, logs, preview and delivery.
- Add user-visible job states, actionable errors, cancellation/retry/resume and output history.
- Add admin/operator observability: worker health, queue depth, resource use, render performance, failed jobs and cost/usage.
- Verify responsive browser UX and accessibility; no local desktop GUI is required.
- **Exit:** a user completes the entire production lifecycle using only a browser, with no local tools or manual filesystem steps.

### C8 — Online end-to-end acceptance, resilience and release readiness
- Run the complete acceptance suite against an isolated online staging environment and the exact candidate commit.
- Execute real cloud Blender and FFmpeg rendering; validate .blend reopen on a cloud worker and inspect actual rendered visual evidence.
- Exercise concurrent jobs, queue saturation, worker loss, timeout, cancellation, retry, object-storage failure, database outage and recovery.
- Run security review: authentication, authorization, secrets, tenant/private-workspace boundaries, upload/asset ingestion, SSRF/egress, command execution, container isolation and artifact access.
- Run load/performance/cost benchmarks for CPU and GPU profiles where available.
- Verify backup/restore, retention, monitoring/alerts, incident runbook and operational handoff.
- **Exit:** all mandatory online gates pass on one exact candidate SHA; residuals are documented; owner explicitly approves production release.

## 6. Parallel marathon workstreams

Parallelize discovery and independent implementation, but serialize shared-contract changes and release integration. No concurrent edits to the same files or schemas.

| Workstream | Specialization | Scope | Required evidence |
|---|---|---|---|
| W0 — Architecture & integration | Principal architect / integration lead | C0 baseline, dependency map, contracts, provider decisions, file ownership, integration checkpoints | Approved architecture decision record, blocker map, interface contracts |
| W1 — Cloud control plane | Backend/platform engineer | API containerization, auth/session, project APIs, DB state, configuration/secrets, health | Staging API contract and browser project persistence |
| W2 — Queue & worker platform | Distributed-systems engineer | Durable queue, leases, worker image, job isolation, retries, cancellation, scaling | Real worker jobs and fault-injection recovery report |
| W3 — Object storage & assets | Storage/asset engineer | Object storage adapter, catalog, asset ingestion, checksums/licences, signed access | Browser asset selection and remote worker asset resolution |
| W4 — Blender native engine | Blender/Python engineer | Headless Blender runtime, scene composer, rigs/actions, cameras/lights, .blend persistence | Real cloud asset-driven scene, frames, reopen and provenance |
| W5 — FFmpeg/media pipeline | Media pipeline engineer | Encoding, audio/subtitle, ffprobe validation, preview/delivery | Valid cloud-generated MP4 and media report |
| W6 — Nemotron & agents | AI/agent engineer | NIM provider, agent DAG, ToolGateway, budgets, approvals, traces | Live authorized provider probe plus deterministic agent contract tests |
| W7 — Browser product UX | Frontend/product engineer | Browser-only project, assets, agent, render, preview and delivery workflow | Browser E2E with no local executable dependency |
| W8 — Security/reliability/QA | Independent QA/SRE/security | threat model, isolation, adversarial tests, load/fault injection, observability, recovery | Independent gate report with PASS/BLOCKED per requirement |
| W9 — Release/documentation | Release engineer / technical writer | reproducible environments, operator docs, runbooks, cost/limits, evidence bundle | Versioned deployment/runbook and acceptance dossier |

### Parallel dependency rules
- W0 establishes and freezes API, job, asset, storage and render contracts before dependent parallel work begins.
- W1, W2 and W3 can proceed in parallel after contracts are agreed.
- W4 and W5 can build/test against versioned worker interfaces while W2 builds the runtime image; integrate when the worker contract is stable.
- W6 can develop provider/agent contracts and deterministic tests in parallel; live inference is gated by credentials, cost limits and owner authorization.
- W7 can build browser flows against a versioned API contract and test fixtures while backend lanes proceed; mock API tests do not count as online acceptance.
- W8 continuously reviews every lane and blocks unsafe integration; W9 updates docs/evidence after each checkpoint.
- Integration lead merges each reviewed slice serially into the single main branch. No parallel writes to shared files, no feature branches, no force-push.

## 7. Marathon execution sequence

1. **Baseline freeze:** record main SHA, workflow status, current modules, existing cloud capabilities, tests and exact open blockers. No rebuild of already working components.
2. **Contract sprint:** freeze and test Cloud Contract v1 (JobEnvelope, state machine, object/asset references, queue/storage ports, worker profile and security boundaries); provider adapters follow only after owner decisions.
3. **Parallel build sprint:** execute W1–W8 in isolated scopes with focused tests and continuous QA; prioritize the thinnest real online vertical slice.
4. **First online vertical slice:** browser login → create project → upload approved fixture → enqueue job → cloud worker Blender render → FFmpeg MP4 → object storage → browser playback/download.
5. **Feature convergence:** integrate Asset Studio, multi-shot scene composition, audio/subtitles, agents, progress/logs and failure recovery.
6. **Reliability/security marathon:** concurrent jobs, worker termination/recovery, timeout/cancel/retry, malicious asset fixtures, access control, backup/restore and load/cost benchmarks.
7. **Final online acceptance:** run all mandatory tests on isolated staging, collect immutable artifacts and hashes, independent review, reconcile roadmap/architecture/QA/report, then request owner release approval.

## 8. Online acceptance matrix

| Gate | PASS evidence | Explicit failure / non-evidence |
|---|---|---|
| Browser-only operation | Full user flow from supported browser with no local tools | Laptop Blender/Python/FFmpeg used to complete a production job |
| API and persistence | Authenticated project CRUD and durable state in staging | Local filesystem-only persistence |
| Asset pipeline | Approved pinned asset fetched by worker and hash-verified | Asset path exists only on developer workstation |
| Blender rendering | Cloud worker executes native Blender and produces real frames | Mock adapter, generated JSON, Docker build, or CI unit tests only |
| Native project | .blend uploaded, reopened by a cloud Blender worker, provenance verified | File merely exists or is not reopen-tested |
| FFmpeg delivery | Cloud FFmpeg creates MP4; ffprobe validates streams and timing | Pre-existing/local MP4 or extension-only validation |
| Job reliability | Lease/heartbeat/retry/cancel/restart tests with durable outputs | Happy-path-only job or duplicate/corrupt output |
| Nemotron agents | Exact live model/provider probe and bounded approved task when authorized | Mock response described as live inference |
| Security | Independent cloud threat/security test with no unresolved critical/high blocker | CI green alone or unreviewed public endpoints |
| Observability and cost | Logs, metrics, alerts, resource/cost profile and runbook | No visibility into worker failure or runaway usage |
| Final acceptance | Exact candidate SHA, complete evidence dossier, owner sign-off | Prior SHA evidence, local-only tests, or unapproved deployment |

## 9. Environment and deployment policy

- **Development:** local code editing and CI are allowed, but local execution is not a user-facing production dependency and does not satisfy online acceptance.
- **CI:** lint, unit, contract, security, container build and deterministic tests run in GitHub Actions. Hosted Blender smoke may supplement, not replace, staging acceptance.
- **Cloud staging:** isolated non-production environment for actual online integration and rendering. Provisioning, paid services, secrets, external provider activation and deployment require explicit owner authorization and a confirmed cost envelope.
- **Production:** no production deployment, public publishing, domain cutover, destructive migration or production data change without separate explicit owner approval after staging acceptance.
- **Secrets:** never commit credentials, API keys, storage keys or passwords. Use a cloud secrets manager and short-lived workload identity.
- **Database:** preserve the existing production database and data; staging must be isolated. No production database mutation is implied by this roadmap revision.
- **Branching:** one GitHub branch, `main`, remains the single source of truth. Use scoped commits and sequential integration; do not create branches.
- **No false completion:** every gate is PASS only when its stated evidence exists on the exact candidate SHA. Otherwise mark OPEN or BLOCKED with reason, owner/dependency and next action.

## 10. Decisions still requiring evidence or owner input

The roadmap does not assume a cloud vendor, GPU quota, budget, region, or live Nemotron credential. C0 must compare suitable options against:
- persistent/container worker support and headless Blender compatibility;
- CPU/RAM/disk and optional GPU availability, quotas and pricing;
- object storage, egress, queue, database, secrets and observability support;
- deployment automation, isolation controls, backup/restore and operational burden;
- total cost per preview and per finished minute of video.

The exact provider, region, GPU profile, budget ceiling, retention period and staging authorization must be recorded before paid infrastructure is provisioned. These are decision gates, not reasons to design around a laptop.

## 11. Final product acceptance definition

The product is accepted only when a trusted user can use a browser to submit an approved production, see its cloud job progress, and receive a visually reviewed, technically valid MP4 plus a reopenable native .blend and provenance bundle generated entirely by cloud services. The system must survive defined worker/job failures, protect project assets and credentials, expose operational telemetry and pass security/performance checks on the exact candidate SHA.

**No physical laptop render, local Blender installation, local Python runtime, or local FFmpeg installation is a mandatory acceptance criterion. Cloud staging end-to-end rendering is mandatory.**



# EXECUTIVE PRODUCT DECISION — PRIVATE STUDIO / PRODUCTION-FIRST (2026-12-26)

**This section is the highest-priority authority in this roadmap and supersedes every conflicting identity, access-control, and delivery assumption below.**

## Product operating model
- This is a **private internal application**, used by the owner and a small trusted team.
- The owner and team use **one shared username and one shared password**. The product needs a straightforward login screen and a single configured credential pair; it does not need a public account system.
- No public registration, per-user identity registry, admin token issuance, OIDC/SSO, tenant model, project membership, per-user project ownership, multi-role permission matrix, or SaaS account administration.
- Do not spend engineering cycles extending the P1 identity/project-isolation system. Treat that work as superseded overengineering for this product. During the finalization session, simplify the active login path to the shared credential pair with secure password hashing, protected configuration/secrets, session expiry/logout, and local/private-network exposure controls. Do not remove existing data or perform a risky auth rewrite without tests.
- Basic operational safety remains mandatory: protect secrets, validate input, constrain file paths, restrict executable tools, and keep Blender/asset imports safe. These are production safeguards, not multi-tenant identity features.
- The application remains local-first/private by default. Any LAN access is deliberate and restricted to the trusted internal network. Public internet exposure is out of scope.

## Product priority
The product's success is measured by its ability to produce a finished, reviewable video reliably. Engineering priority is:
1. Blender Native + Python production engine.
2. Production JSON compiler, scene graph, shot/timeline orchestration.
3. Asset Studio and verified asset-to-scene pipeline.
4. Character/prop/environment composition, animation, cameras, lighting and materials.
5. Reliable render worker, resumability, cancellation, recovery and resource control.
6. Audio, narration/subtitles, FFmpeg editing/composition and export.
7. Production workspace UX that makes the full workflow usable without hand-editing JSON.
8. Nemotron-powered specialist agents that materially accelerate engineering and production, under bounded tools and human approval.
9. Regression, Windows packaging, operator setup and final acceptance.

A login is a small prerequisite, not a product workstream. No further identity architecture work is allowed to displace production-engine work unless a concrete security defect blocks private operation.

## Single-session finalization objective
Run one coordinated, time-boxed engineering marathon on the existing main branch. Parallelize independent analysis, implementation and test lanes; serialize shared-contract integration and final acceptance. The session is complete only when the application can take one representative production brief/manifest through native Blender scene generation, render, post-production and verified MP4 delivery on the target Windows environment, or when every remaining blocker is explicitly evidenced and classified.

### Parallel lanes
| Lane | Owner/agent specialization | Scope for the marathon | Required exit evidence |
|---|---|---|---|
| A — Production core/compiler | Product architect + Python platform engineer | Audit and close Production JSON validation, semantic compiler, project/shot/timeline contracts, deterministic scene/render plan and error reporting. | Valid/invalid manifest fixtures; deterministic compile test; end-to-end orchestration contract. |
| B — Blender native engine | Blender Python engineer | Native Blender background execution; scene creation; collections/assets; materials; lighting; cameras; animation/keyframes; render settings; version/capability detection; useful diagnostics. | Real Blender smoke on Windows; saved .blend; rendered frame sequence with metadata; no mock-only acceptance. |
| C — Asset Studio/pipeline | Asset/library engineer + technical artist | Built-in starter asset library, search/catalog UX, licence/source metadata, checksums, safe staging/import, version pinning, missing-asset fallback. | At least one verified environment/prop/character asset imported into the acceptance scene; asset manifest and provenance. |
| D — Scene, animation & camera | 3D scene composer + animation/camera director | Brief/storyboard-to-shot mapping, scene composition, character/prop staging, motion, camera movement, continuity, timing and transitions. | Multi-shot scene fixture with visible motion and camera changes; preview/contact sheet and shot metadata. |
| E — Render worker/reliability | Runtime/worker engineer | Durable queue, single-worker guarantees, heartbeat/lease, retry boundaries, cancellation, restart recovery, per-job workspace, resource/time limits and useful progress. | Fault-injection tests plus a real interrupted/restarted job recovery test; no duplicate terminalization or corrupted outputs. |
| F — Audio/post-production | Audio/editorial + FFmpeg engineer | Narration/audio track integration, subtitles, timeline synchronization, transitions, mix/normalization policy and final encode. | FFmpeg smoke and final MP4 probe validating codec, dimensions, frame rate, duration, audio/subtitle presence where requested. |
| G — Production UX | Frontend/product engineer | One coherent workflow: create/open production, import brief/JSON, storyboard/shot review, asset selection, preview, render progress, output review and download/open folder. Login remains a simple shared credential screen. | Browser/UI smoke for the actual production path; no dead controls or mock-only success. |
| H — Nemotron agents | AI/agent engineer | Verify Nemotron provider capability and configuration; orchestrator; Python engineer, Blender engineer, asset, storyboard, QA and security specialist roles; typed ToolGateway; scoped context; budgets; approvals and traceable run records. | Provider capability probe (live only when credentials and explicit owner authorization exist); deterministic mock contract tests; at least one useful bounded agent task in the product. |
| I — QA/release engineering | Independent QA/security/release engineer | Cross-lane regression, Windows clean-start, Blender/FFmpeg/Inkscape dependencies, packaging, secrets scan, asset licence audit, backup/recovery, operator guide and known-limitations report. | Full test matrix, real production evidence bundle, clean-machine startup checklist, no secrets in repo, explicit PASS/BLOCKED per gate. |

### Parallel execution and integration rules
- Start with a short read-only baseline audit: current main SHA, working tree/environment assumptions, existing tests, current CI and real feature gaps. Do not reimplement completed features.
- Lanes A–H may work in parallel only on non-overlapping files/contracts or isolated task workspaces. Each lane declares files, interfaces, tests and dependencies before editing.
- Lane I runs independently against each integration checkpoint and may block acceptance.
- Use file/path locks. No two agents edit the same file concurrently. Shared schemas, API contracts, renderer interfaces and roadmap edits are integrated serially by the integration lead.
- Keep one authoritative integration path on main; do not create branches. Commit small coherent slices to main after diff review and relevant tests.
- Heavy Blender renders and Nemotron calls are concurrency-limited to the target machine/service budget. Prefer lightweight previews during development; reserve the full render for acceptance.
- Every agent reports: changed files, exact commit, tests actually run, evidence/artifacts, known gaps and next dependency. No claims based on stubs, mocks, architecture text or a successful Docker build alone.
- Do not deploy, publish, provision paid infrastructure, activate external services, or use live Nemotron inference without the owner's explicit authorization. Do not put API keys or shared login credentials in Git.

### One-session marathon sequence
| Stage | Focus | Completion checkpoint |
|---|---|---|
| 0. Baseline & freeze | Verify main/CI; map existing code to lanes; freeze scope; define one acceptance production fixture. | Baseline report and lane file ownership map. |
| 1. Parallel deep audit | All lanes inspect implementation and tests; QA identifies blockers; architect resolves interface conflicts. | Prioritized P0/P1 defects with evidence; no speculative rebuild. |
| 2. Parallel implementation | Lanes A–H close independent production-critical gaps; lane I tests continuously. | Each lane has code + focused tests + reviewable evidence. |
| 3. Integration convergence | Merge lane slices serially on main; resolve contract drift; run full Linux/Windows contracts. | One stable integrated candidate SHA. |
| 4. Native production acceptance | On Windows, run actual brief/manifest → asset import → Blender .blend/frames → audio/FFmpeg → MP4; inspect visuals and metadata. | Reproducible acceptance project and evidence bundle. |
| 5. Recovery & usability | Exercise cancel/restart/failure paths; verify login, clean startup, output access, UI workflow and operator instructions. | No critical blocker in the private single-operator/team workflow. |
| 6. Final gate | Full regression, CI, dependency/security/licence scan, docs/roadmap reconciliation and owner review. | FINAL PASS only if every mandatory gate passes; otherwise BLOCKED with exact residuals. |

### Final acceptance definition (production-first)
A successful finalization must demonstrate:
1. One shared username/password login works for owner and trusted team; no public signup or per-user administration exists.
2. A representative production brief/Production JSON is validated and compiled into a deterministic shot/scene plan.
3. Verified local assets are resolved and imported into a native Blender scene with traceable provenance.
4. At least two shots demonstrate scene composition, camera variation and actual animation/motion.
5. Blender produces a saved native .blend file and real rendered frames on Windows using the supported Blender Python API.
6. FFmpeg composes the rendered sequence into a playable MP4; audio/narration/subtitles are included when present in the fixture.
7. The browser/desktop workflow exposes progress, meaningful errors, preview/evidence and the final output.
8. Queue restart/cancellation/failure handling preserves job integrity and produces recoverable state.
9. Tests and CI pass for the exact final candidate SHA; real render evidence is reviewed independently.
10. Setup and operation are repeatable on the target Windows machine. No deployment or public release is implied.

**Do not call the product production-ready if the only evidence is unit tests, mock Blender adapters, generated JSON, a Docker image build, or CI smoke tests.** Real Windows Blender-to-MP4 evidence is mandatory.

### Explicitly deferred / out of scope
- Public SaaS and multi-tenant architecture.
- OIDC, SSO, OAuth, per-user accounts, user invitations and token administration.
- Project membership, role matrices and per-user job ownership.
- Cloud deployment, horizontal worker scaling, managed queues/object storage, paid services.
- Live hosted Nemotron inference until the owner supplies credentials and explicitly authorizes it.
- New product features unrelated to end-to-end video production.

### Existing P1 identity implementation disposition
The P1 identity/project isolation implementation was completed and its then-current CI passed, but it is **not a product requirement for this private application**. Do not extend it. During implementation, reduce the operator-facing access model to one shared username/password while preserving basic private-app security. Existing project/job records must remain usable; avoid destructive migrations. The simple login implementation is accepted when the same configured credentials work for all trusted internal operators and credentials remain outside source control.


## AUTHORITATIVE ROADMAP REVISION — NEMOTRON MULTI-AGENT + ASSET-DRIVEN BLENDER
Revision date: 2026-12-25
Status: TARGET ARCHITECTURE WITH R1–R8 FOUNDATIONS IMPLEMENTED — see the dated R1–R8 implementation checkpoint and the latest release-readiness report for code evidence and outstanding acceptance gates.
Scope: this is the controlling product-direction revision for AI, engineering agents, asset management, and Blender scene production.

### Authority and supersession
This revision is the current authority for the next implementation roadmap. Where older sections below conflict with this revision, this section takes precedence. In particular, it supersedes the AI Workforce v1 restrictions that made Kilo Code the only model-invocation path, limited the product to one in-app agent, prohibited direct model API integration, and deferred multi-agent execution. Those earlier decisions remain as historical records of the v1 baseline, not current product constraints.

- Nemotron becomes the primary AI reasoning and agent engine inside the application.
- Kilo Code remains an optional manual developer fallback and external coding environment; it is no longer the only AI execution path.
- The application gains a governed multi-agent engineering workforce, not merely prompt templates or a chat assistant.
- Blender remains the native 3D scene and render engine. Python through Blender's supported API is the scene-automation layer.
- A first-class local Asset Studio and curated asset library become prerequisites for high-quality asset-driven scenes.
- Existing Production JSON, schema/semantic validation, approvals, shared timeline, SVG/Inkscape 2D pipeline, audio workflow, FFmpeg composition, provenance, and durable render orchestration are retained and extended rather than replaced.
- This amendment changes the roadmap and target architecture only. No code, assets, credentials, CI configuration, or release state is changed by this document update.

### 1. Revised product vision
Build an AI-assisted, local-first cinematic production studio where the user describes a production or engineering goal and a coordinated group of specialized agents can inspect the project, plan work, edit approved application code, discover and install licensed 3D assets, compose Blender scenes, run tests, inspect render evidence, and prepare a reviewable delivery.

The product must provide two coordinated workspaces:
1. **Engineering Workspace** — AI agents maintain and improve the studio itself: architecture, Python application code, Blender integration, asset catalog, test coverage, diagnostics, documentation, and build reliability.
2. **Production Workspace** — creative/production agents transform approved source material and declarative Production JSON into asset-driven Blender scenes, precise 2D overlays, synchronized narration, and final video.

The application remains a production tool. It does not become a curriculum authoring system or an authority for academic facts. Source material and user-approved facts remain authoritative.

### 2. Nemotron as the primary AI engine
Use NVIDIA Nemotron as the default model family for planning, coding assistance, tool selection, structured outputs, multimodal review, and agent coordination.

#### 2.1 Initial inference route
- Initial integration target: NVIDIA NIM hosted/serverless API, using the official supported endpoint and authentication flow.
- A local model server is optional future deployment, not an MVP assumption. The known target workstation has limited RAM and integrated graphics; do not require local large-model inference or Docker/GPU infrastructure to use the application.
- The model provider must be behind a replaceable NemotronProvider interface. Keep model IDs, endpoint, API version, limits, and capabilities in a model registry/configuration, not scattered through agent code.
- NVIDIA advertises free serverless API endpoints for development, but availability, model access, quotas, rate limits, and terms may change. The application must detect and display actual entitlement/limit responses; never promise unlimited or permanent free tokens.
- The initial proof-of-integration should use one available Nemotron endpoint, preferably a Lightning-class model for routine agent tasks. Candidate higher-capability routes include Super VL for visual/multimodal inspection and Ultra for complex planning/code review, subject to actual endpoint availability, cost, and compatibility checks.
- Do not assume every Nemotron model/version supports the same tool-calling, structured-output, image-input, or reasoning parameters. Add a startup/capability probe and per-model contract tests. When native tool calling is unavailable or unreliable, use a strict structured action proposal that the local policy engine validates; never execute raw model text as a command.
- The default route may not silently switch to a different model/provider. Any alternative route must be visible in the run record and user settings.

Official technical references to verify during implementation:
- NVIDIA Nemotron family and deployment options: https://developer.nvidia.com/topics/ai/Nemotron
- NVIDIA NIM model/API catalog: https://build.nvidia.com/explore/discover
- NVIDIA NIM function/tool calling documentation: https://docs.nvidia.com/nim/large-language-models/latest/function-calling.html
- NVIDIA Nemotron developer repository: https://github.com/NVIDIA-NeMo/Nemotron

#### 2.2 Model routing policy
Maintain a capability-based registry rather than hard-coding one model for every job:
- **Routine/specialist execution:** a currently available Nemotron Lightning/Nano endpoint for bounded file analysis, metadata classification, small patch proposals, test triage, and repetitive specialist subtasks.
- **Visual/multimodal inspection:** a Nemotron Super VL or Nano Omni-class endpoint only when the selected endpoint accepts image/video inputs and passes a visual-evaluation fixture.
- **Complex planning and independent review:** a Nemotron Ultra/Super-class endpoint when available and when the quality benefit justifies its usage cost.
- **Unavailable or over-budget model:** pause the task with a clear explanation; do not silently substitute another provider or claim a task was completed.
- Model routing decisions, exact model ID, provider endpoint label, token usage if returned, latency, retries, and cost/limit metadata must be recorded per agent run.

#### 2.3 Privacy, credentials, and budget controls
- Store API credentials in the operating system's protected credential store (Windows Credential Manager or a compatible secure keyring). Never write keys to Git, project manifests, logs, screenshots, telemetry, or ordinary settings files.
- The user explicitly enables external inference and chooses which project context/files may be sent. No entire-repository upload by default.
- Provide a local-only mode that disables all network inference and keeps the manual Kilo Code workflow available.
- Add per-task and per-session token/usage budgets, maximum model turns, timeouts, retry ceilings, cancellation, and a visible usage ledger.
- Show the model, context scope, estimated/actual usage where available, and whether the call is hosted or local before/after execution.
- Treat source files, imported documents, asset metadata, and model outputs as untrusted data. Prompt injection in source material must never expand agent permissions.

### 3. Multi-agent workforce inside the application
Agents are named, versioned roles with clear instructions, input/output contracts, model capability requirements, and tool permissions. They may share the same Nemotron model family; they are not required to be separate model deployments.

#### 3.1 Supervisory and planning agents
1. **Studio Orchestrator / Engineering Manager** — receives the user's goal, breaks it into task DAGs, assigns specialist agents, tracks dependencies, locks conflicting files, coordinates retries, and reports blockers. It cannot approve its own work or bypass permissions.
2. **Product & Repository Architect** — inspects the current codebase, defines interfaces, identifies impact, updates implementation plans, and prepares bounded engineering tickets.
3. **Technical Planner** — converts approved tickets into acceptance criteria, file scope, test plans, risk level, and dependency order.

#### 3.2 Required engineering agents
4. **Python Platform Engineer Agent** — owns application architecture, Python modules, CLI/GUI integration, data contracts, job state, storage, APIs, and error handling.
5. **Blender Python Engineer Agent** — owns bpy scene automation, asset import, collections, object transforms, cameras, lighting, materials, rig/action integration, keyframes, Eevee/Cycles settings, and background-render diagnostics.
6. **Asset Library & Licensing Agent** — discovers candidate assets from approved sources, records source and licence, validates format/metadata/dependencies/checksums, prepares previews, and recommends curated starter packs. It cannot approve uncertain licences.
7. **3D Technical Artist / Scene Composer Agent** — maps visual briefs and approved storyboard shots to reusable scene layouts, asset instances, composition, scale, palette, depth, staging, and continuity.
8. **Animation & Camera Director Agent** — specifies character actions, timing, motion paths, camera grammar, transitions, pacing, and scene-to-narration synchronization using declarative operations.
9. **Test & Render QA Agent** — writes or updates tests, runs approved test profiles, validates frame counts/codecs/timing, inspects render contact sheets and visual evidence, and reports defects. It cannot approve its own output.
10. **Security & Code Review Agent** — reviews patch scope, dependency/license risks, path handling, secret exposure, imported asset hazards, and tool permissions; may block a task pending remediation.
11. **Documentation & Roadmap Agent** — updates the single authoritative roadmap after approved implementation batches and keeps setup, evidence, decisions, and outstanding gates accurate.

#### 3.3 Production support agents
12. **Visual Art Director** — owns style bible, reference analysis, shot-level art direction, palette, materials, lighting, and visual quality rubric.
13. **Storyboard & Scene Planner** — converts only approved source content into shot plans, visual metaphors, transitions, and exact timing.
14. **Narration & Editorial Agent** — aligns approved narration, subtitles, timing, pacing, and edit decisions. It must preserve the source wording where exact text is required.

The Orchestrator may use a small subset of agents for a simple task. It must not invoke every role for every request. The two required engineering tracks—Python Platform Engineer and Blender Python Engineer—must be active for the asset-driven Blender integration, with QA and security review assigned independently.

### 4. Agent execution and permission model
An agent must be able to perform useful engineering work inside the application, not merely return advice. Its execution path is governed by the following controlled tools:

- Repository/project inspection: list/search/read files, inspect manifests, schemas, tests, history, and diagnostics.
- Patch workflow: prepare unified diffs against an explicitly scoped file allowlist, show the diff, apply only within the active task workspace, and preserve rollback/revision history.
- Test workflow: invoke only registered test profiles and approved executable paths; capture exit code, stdout/stderr, duration, and artifact paths.
- Asset workflow: search approved catalogs, download to staging, verify checksums, inspect license/metadata, validate file structure, then install into the managed library.
- Blender workflow: invoke trusted internal scene-building APIs and allowlisted bpy operations from declarative scene data; generate preview renders and contact sheets.
- QA workflow: inspect logs, frame metadata, image samples and output manifests; create issue records and bounded repair tasks.
- Git workflow: inspect status/diff/history and prepare a commit summary. No autonomous push, merge, release, or deployment.

Permission tiers:
- **Read:** safe inspection within the selected project/repository.
- **Propose:** create plans, code diffs, asset selections, and render settings without applying them.
- **Apply scoped change:** after the user starts/authorizes a task, agents may apply non-destructive changes only to that task's approved file scope and staging workspace.
- **Run approved operation:** execute registered tests, asset validation, Blender preview, or render jobs with resource/time limits.
- **Owner-only actions:** credentials, destructive file deletion, broad dependency changes, schema-breaking migrations, Git commits/pushes/merges, branch operations, deployments, publishing, and final production approval require explicit owner approval.

Non-negotiable safeguards:
- No unrestricted shell access for model-generated commands.
- No eval, exec, arbitrary generated Python, downloaded install scripts, or imported Blender text blocks executed from an asset.
- Model output is a proposal/data structure. Trusted application code validates and maps it to allowlisted operations.
- Blender imports must disable automatic execution where supported and reject or quarantine unreviewed scripts, drivers, handlers, external dependencies, and unsafe paths.
- Agents may not alter their own permissions, change the approval policy, expose credentials, self-approve, or hide failed tests.
- All actions must have actor, role, model/provider, input references, output hashes, tool names, timestamps, status, and human decision recorded.
- Cancellation and restart must leave a recoverable run state; repeated actions must be idempotent where practical.

### 5. Multi-agent orchestration architecture
Use a durable, local-first task graph (DAG) with an explicit run state machine. A full multi-agent framework may be evaluated, but the product must not depend on a specific framework until a benchmark proves it is necessary.

Minimum architecture:
- **NemotronProvider** — API client, capability registry, timeouts, usage accounting, structured response parsing.
- **AgentRegistry** — role ID/version, system policy, required capabilities, tool permissions, output schema, and test fixtures.
- **AgentOrchestrator** — task decomposition, agent assignment, dependencies, bounded retries, cancellation and scheduling.
- **ToolGateway** — permission checks and typed, allowlisted application operations.
- **WorkspaceManager** — scoped staging folders, patch queues, path locks and safe promotion into the main working tree.
- **RunStore** — durable local records of task graph, agent turns, prompt/context hashes, model metadata, diffs, tool calls, test output and decisions.
- **ApprovalManager** — review queue, approve/revise/reject, owner-only action gates, and stale dependency propagation.
- **EvidenceStore** — screenshots, contact sheets, render manifests, test reports, asset license records and output hashes.

Parallelism rules:
- Read-only analysis, independent research, separate test suites and isolated asset inspection may run in parallel.
- Two agents must not write the same file concurrently. Use file/path locks and isolated staging patches.
- Integration into the single authoritative main working tree is serialized after diff review and conflict checks. No extra Git branches are created.
- Heavy Blender rendering and model inference must be concurrency-limited to respect target workstation RAM/CPU and service quotas.
- The Orchestrator must explain why a task is serial or parallel and must surface blocked dependencies rather than pretending all agents completed.

### 6. First-class Asset Studio
The application must provide a browsable and maintainable local asset library. The user must not need to manually visit many websites and move assets into project folders one by one.

Asset categories:
- Rigged humanoid/cartoon characters and character parts.
- Character actions and animation clips.
- Buildings, streets, rooms, landscapes, fantasy environments and modular kits.
- Props, vehicles, plants, creatures, educational objects and mathematical manipulatives.
- Materials, PBR textures, HDRIs, lighting setups, camera rigs and reusable scene templates.

Required Asset Studio capabilities:
- Search, categories, tags, filters, favorites and visual thumbnails.
- 3D preview or representative turntable/preview image where feasible.
- Asset detail page with author/source URL, exact licence identifier, attribution obligations, commercial-use flag, file formats, version, file size, dependencies, compatible Blender version, checksum, and install status.
- One-click install to a managed local library, on-demand download, duplicate detection, cache management and offline status.
- Add-to-project and pin-version functions so a project remains reproducible if the online catalog changes.
- Curated starter packs and optional expansion packs; no indiscriminate bulk downloads.
- Local search must work without a network after assets are installed.

Initial source candidates (each individual asset and package must be checked at acquisition time):

- Blender's native Asset Browser and local Asset Libraries — browse and reuse installed assets inside Blender.

Do not represent an entire marketplace as uniformly free or CC0. Record the exact licence and source for each acquired asset. The user must be able to see which assets are safe for the intended use.

### 7. Asset-driven Blender Native Scene Composer
Extend the existing Blender Adapter; do not replace the current compiler, approval gates, frame timebase, worker, or orchestrator.

Required scene-generation capabilities:
- Asset resolver maps stable asset_id values to installed, version-pinned local assets.
- Asset importer supports verified .blend libraries and tested interchange formats such as glTF/GLB and FBX; each format is enabled only after a real import/transform/material/action smoke test.
- Scene composer assembles environment collections, characters, props, camera, lights and typography from declarative Production JSON/RenderPlan data.
- Character controller maps approved semantic action IDs (for example idle, walk, point, wave, explain) to installed actions; retargeting is a separate acceptance gate and must not be assumed to work for every rig.
- Motion system supports keyframes, transforms, visibility, camera paths, easing, constraints and timing through trusted builder functions.
- Camera Director provides reusable framing, tracking, dolly, pan, orbit and focus presets with bounded parameters.
- Lighting Director provides tested day/night, studio, magical, classroom and outdoor rigs.
- Material/style system preserves a coherent art direction across shots; assets must be normalized to selected scale, units, orientation, shading and color management.
- TypographyBuilder keeps exact text, numbers and mathematical notation as deterministic Blender text objects or SVG overlays, separate from AI-generated image textures.
- EEVEE is the default preview/fast-render engine; Cycles is an optional higher-quality route when hardware and render budget allow.
- Existing primitive/procedural geometry remains a fallback for missing assets and neutral tests; it is not the intended final visual quality ceiling.

All scene instructions remain declarative and schema-validated. Do not allow an agent to submit arbitrary bpy scripts for direct execution. Trusted Python builders translate approved scene specifications to Blender operations.

### 8. Engineering Workspace and Agent Control Center
Add an in-app control surface for managing the agent workforce.

Required panels:
- **Mission/Task Board:** goals, subtasks, owners/agents, dependencies, priority, status, due gates and blockers.
- **Agent Registry:** role, description, model capability, current run, tool permissions, enabled/disabled state and version.
- **Run Monitor:** model/provider, context summary, token/usage information where available, duration, turn count, tool calls, retries and logs.
- **Patch Review:** file list, unified diff, risk level, affected tests, approve/apply/reject and rollback.
- **Asset Studio:** library browser, preview, licensing, install and project usage.
- **Blender Preview:** render stills/contact sheets, scene metadata, frame-range preview, logs and render settings.
- **QA/Acceptance:** tests, visual checks, exact-text checks, audio checks, unresolved issues and approval decisions.
- **Settings:** Nemotron endpoint/model registry, secure API-key entry, usage caps, privacy scope, offline/manual mode and concurrency limits.

The UI must show agents doing real work through auditable task state and evidence; decorative agent avatars or unconnected chat panels do not satisfy this requirement.

### 9. Revised implementation roadmap
The existing W0–W7 evidence remains valid for the components it explicitly tested. The following roadmap is the new forward plan; phase completion must be evidenced and must not be inferred from documentation or mocked tests.

**R0 — Roadmap, architecture and contract lock**
- Define NemotronProvider, model capability registry, agent registry, task envelope, tool contracts, run state machine and permission matrix.
- Define asset manifest/catalog schema and version-pinned project asset references.
- Define declarative Blender scene/animation contracts and migration compatibility for existing Production JSON.
- Map current CLI, GUI, Blender Adapter, Worker, Orchestrator, validators and approval store to the new architecture.
- Deliver architecture decisions and test fixtures before implementation.
- Exit: all contracts versioned; compatibility and security decisions reviewed; no conflict with existing Production JSON or approval gates.



### R0 implementation checkpoint — 2026-12-25 (IMPLEMENTATION BASELINE PASS; PHASE IN_PROGRESS)

Implemented on `main`:
- 18 versioned contract definitions for the 14-role registry, task envelope/DAG, permission policy, ToolGateway request/result, run state, scoped patch artifact, evidence report, Nemotron model/profile/inference contracts, untrusted agent proposals, asset metadata/install/project manifest and Blender scene/animation.
- A 14-role specialist registry and a 14-operation permission matrix. The policy checks role-to-operation mapping, permission tier, explicit owner grant for staged asset installation, and confines requested ToolGateway paths to the task-authorized path set.
- `AgentContractValidator` with Draft 2020-12 schema meta-validation, fail-closed unknown contracts, registry/policy consistency checks, DAG duplicate/missing/cycle checks, executable/raw-secret field rejection, safe path checks, verified licence evidence and scene reference/timeline checks.
- `AgentRunStateStore` with validated durable run records, explicit transition graph, attempt/event history, terminal-state enforcement and owner-only review decisions before approval-gated success.
- `WorkspaceFileLockManager` with exclusive path locks; conflicting same-path writes are rejected, distinct paths can be locked independently, and paths resolving outside the workspace are rejected.
- Compatibility regression coverage proving the existing valid, minimal and complex Production JSON fixtures remain accepted unchanged.

Evidence:
- Core contracts: [commit f4e139b](https://github.com/koenbroto25/cinematic-json-blender-studio/commit/f4e139b1923208eb1697bfab7a6ead777c99739b).
- Permission/run-state/lock implementation and hardening: [commit 7b91cd3](https://github.com/koenbroto25/cinematic-json-blender-studio/commit/7b91cd38b8af75ba400af0b27a924c7a77986103).
- [CI run 51808893536](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51808893536): **3/3 jobs PASS** — production-contract 211 tests on Linux, windows-contract 211 tests, SVG/FFmpeg smoke PASS.

Status: **R0 implementation baseline PASS; R0 phase remains IN_PROGRESS pending final owner/architecture review and remaining contract-evolution review.**

Still open before R0 exit:
- Add explicit additive schema-evolution/version-migration fixtures beyond the existing unchanged Production JSON compatibility tests.
- Complete the cross-document architecture/security decision review and record owner sign-off.
- Review whether the declarative Blender contract needs separate richer character-action and camera/light-preset subcontracts before implementation freeze.

Important boundary: the permission checker, run-state store and lock manager are tested foundations; they are not yet wired into a full live agent scheduler, ToolGateway executor or desktop control center. This R0 evidence does not prove Nemotron live inference, asset downloads/installation, asset-driven Blender scene import/render, patch application/rollback UI or visual acceptance. Those remain later implementation and acceptance work. R1 live Nemotron verification is separate and requires an approved credential/configuration; no live model call was made here.

**R1 — Nemotron provider and inference proof**
- Implement NIM API adapter and protected credential storage.
- Add model availability/capability probe, structured-output checks, tool-call checks, timeout, retry, rate-limit and usage accounting.
- Run real small neutral tasks on an available Nemotron endpoint; record exact model, request settings, response, token/usage metadata, latency, quota behavior and evaluation.
- Keep mocked CI independent from live API acceptance.
- Exit: live endpoint works for approved development tasks; JSON outputs validate; tool routing is safely mediated; privacy and quota behavior is documented.

**R2 — Agent Registry and Orchestrator**
- Implement the Orchestrator and versioned specialist agents.
- Implement task DAG, dependencies, scoped context, run history, stale-state propagation, cancellation, bounded retries and conflict locks.
- Start with two required engineering agents (Python Platform Engineer and Blender Python Engineer), plus Asset Librarian, QA and Security Reviewer.
- Add production-facing Art Director, Storyboard, Scene Composer and Narration/Editorial agents after engineering workflow passes.
- Exit: a multi-agent task can be decomposed, executed in permitted stages, recorded, reviewed and resumed without conflicting writes.

**R3 — Engineering Tool Gateway and patch execution**
- Implement repository/project inspection, scoped patch generation/application, diff preview, allowlisted test runner, Blender preview runner, asset validation tools and evidence capture.
- Add per-task writable path allowlists, process timeout/resource limits, output capture and rollback/revision support.
- Add independent security review and test review.
- Exit: an engineering agent can complete one bounded Python task and one bounded Blender Python task through the application, with patch diffs, tests and owner review.



**S1 — OS-enforced execution sandbox (security prerequisite; parallel track)**
- Separate process lifecycle management from security containment. `run_bounded` remains a timeout/process-tree supervisor and must never be described as a sandbox.
- Introduce an explicit sandbox policy for agent-launched tests, Blender scripts and other executable tools: `required`, `best_effort`, and owner-controlled `disabled` modes. The agent runtime must use `required`; unavailable/unsupported enforcement must fail before child-process creation, with no silent unsandboxed fallback.
- **Linux backend:** capability-detect Bubblewrap (`bwrap`) and enforce a private mount namespace, read-only system/runtime mounts, an explicit writable task workspace and temporary directory, and network namespace isolation by default. Any additional Blender runtime/library/cache mounts must be explicit and documented. Apply OS resource limits only where enforcement is verified.
- **Windows backend:** evaluate and implement an actual restricted execution boundary (AppContainer/restricted token plus filesystem ACL and network policy). Job Objects may supplement process/memory/time limits but are not filesystem/network isolation. Until the full boundary is verified, Windows `required` mode must refuse execution.
- Add adversarial integration tests proving workspace writes are allowed, out-of-scope writes and network access are denied, limits are enforced, descendants are contained, and missing/unsupported backends fail closed. Mocked command-construction tests do not count as OS-enforcement evidence.
- Integrate the policy into ToolGateway and every agent-controlled executable path; renderer/Blender calls must not bypass it. Preserve a separately identified trusted-owner local workflow only where explicitly configured.
- Exit: Linux and Windows each have a verified backend or an explicit unsupported/blocked status; no agent task can silently fall back to an unsandboxed process; security evidence is hash-bound and CI/target-OS verified.

**S1 implementation checkpoint — 2026-12-26**
- Linux Bubblewrap backend implemented in `cinematic_studio/core/sandbox.py`. It creates user/PID/network namespaces, makes the host root read-only, binds the task workspace writable, and replaces temporary/home/runtime mount locations with private tmpfs mounts.
- `ToolGateway.tests.run` now requires this backend and returns `blocked` before process launch if Bubblewrap or platform support is unavailable. No ordinary-subprocess fallback is allowed.
- Actual Linux integration test verified a write inside the task workspace, denial of a host-root write, and unavailable network access. Missing-backend and unsupported-platform policy tests also pass.
- G0 run [#51912197113](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51912197113) — **3/3 jobs PASS** on `f0589d63c700ea58c5e0a2a308f03ebc812c2c6d` (Linux production contract, Windows contract, SVG/FFmpeg smoke).
- **Still open:** Windows has no verified AppContainer/restricted-token backend and required agent execution remains blocked there. CPU and memory quotas are not implemented. Wall-clock timeout remains separate process supervision. Sandbox integration currently covers registered ToolGateway test execution; Blender preview/render and any other agent-controlled executable path must be routed through the same policy before broader S1 completion.
- Therefore S1 is **PARTIAL**, not complete and not a release gate pass.

**R4 — Asset Studio and curated Starter Library**
- Implement catalog/metadata schema, local search, categories, thumbnails, 3D preview, license records, checksum, download staging, install, cache and offline behavior.
- Curate a small coherent starter library rather than downloading all marketplace content.
- Validate each starter pack's exact licence, archive safety, Blender compatibility, dependencies and import result.
- Exit: an operator can search, preview, install, add to a project, reopen offline, and reproduce a pinned asset selection.

**R5 — Asset-driven Blender Scene Composer**
- Extend Blender Adapter and trusted bpy builders to resolve and instantiate assets.
- Implement environment composition, character rig/action mapping, prop placement, camera/light presets, text overlays, frame-accurate animation and deterministic render settings.
- Add asset import and rig compatibility fixtures for supported formats.
- Exit: render a short neutral asset-driven scene with a rigged character, environment, action animation, deliberate camera/light treatment, exact text and reproducible .blend/MP4 artifacts.

**R6 — Visual QA and repair loop**
- Implement technical render QA, frame/contact-sheet generation, scene/asset continuity checks, exact text/fact verification, timing/audio synchronization checks and a Nemotron multimodal advisory review when a compatible endpoint is available.
- QA findings become bounded repair tasks assigned to the responsible agent; every repair reruns relevant tests.
- Human visual/audio approval remains mandatory; an AI score cannot release a video.
- Exit: at least one deliberately introduced visual/technical defect is detected, assigned, repaired and shown to be resolved by new evidence.

**R7 — Agent Control Center and integrated workflow**
- Add the Mission Board, Agent Registry, Run Monitor, Patch Review, Asset Studio, Blender Preview and QA/Acceptance views.
- Integrate project open/save, prompt/context selection, agent runs, patch approval, asset use, scene preview, narration and render job controls.
- Keep UI actions backed by durable application services; no fake progress or placeholder agent state.
- Exit: a user can operate one end-to-end bounded engineering/production workflow from the app and inspect every consequential action.

**R8 — Product acceptance and post-finalization pilot**
- Run Linux/Windows contract CI, local Blender EEVEE asset-based smoke, full E2E, audio/video ffprobe, security, licence, cancellation/recovery, offline asset and clean-project reopen tests.
- Benchmark CPU/RAM/render duration and inference usage on the actual target machine.
- Run visual/art-direction review on generated frames and a user-approved short sample.
- Keep the existing rule that the real Kota Numeria production pilot starts only after application acceptance/finalization and the exact source material is confirmed.
- Exit: acceptance evidence is complete, remaining gaps are documented, and the owner explicitly accepts finalization.

### 10. Parallel work plan and integration order
Parallel work is required where dependencies allow, but concurrent writes to shared files are prohibited.

- **Track A — Python Platform Engineer:** provider adapter, agent registry, orchestration, tool gateway, run store, GUI service contracts.
- **Track B — Blender Python Engineer:** asset importer, trusted builders, scene composer, rig/action controller, camera/lighting, render fixtures.
- **Track C — Asset Librarian / Technical Artist:** starter-pack discovery, license evidence, previews, metadata, normalized asset packages.
- **Track D — QA / Security:** contracts, test profiles, attack-surface review, asset safety tests, render validation, evidence templates.
- **Track E — Art Direction:** reusable visual bible, lighting/camera recipes, staging rules, animation rhythm and objective visual rubric.

Execution order:
1. R0 contracts and path/security boundaries.
2. R1 provider foundation can proceed in parallel with R4 asset research/curation.
3. R2/R3 agent orchestration and execution tools can proceed in parallel with Blender builder prototypes in isolated staging.
4. R5 integration occurs only after asset and scene contracts are stable.
5. R6 QA runs continuously against each completed slice; R7 UI follows stable services rather than driving architecture.
6. R8 acceptance is serial and evidence-based.

The Orchestrator should schedule independent reads, asset research and isolated tests in parallel. Shared-file patches and main-tree integration are serialized. The project stays on the single authoritative Git branch main; use task-scoped staging folders and patch review rather than creating Git branches.

### 11. Required acceptance evidence
A phase may be marked DONE only when its artifacts and tests exist and are inspected.

- Nemotron: exact endpoint/model, capability probe, structured output/tool-call evaluation, quota/rate-limit/error behavior, secure credential handling, privacy scope and usage record.
- Agents: role registry, tool permission tests, task DAG, parallel conflict test, cancellation/recovery, run history, patch diff, independent review and human decision.
- Engineering: one real Python app change and one real Blender Python change performed through the in-app workflow, with test output and owner-reviewed diffs.
- Assets: exact source/licence manifest, SHA-256 checksums, archive/import safety, Blender compatibility and offline reopen.
- Blender: asset-driven .blend, expected objects/actions/camera/light, correct text strings, render frames and valid MP4 verified with ffprobe.
- Visual: contact sheet reviewed for composition, style coherence, lighting, character continuity, legibility and pedagogical clarity.
- No test is PASS unless executed. Mocked API tests do not prove live Nemotron access; a valid MP4 does not prove artistic acceptance.
- No release, deploy, publish, or production use without explicit owner approval.

### 12. Target outcome
The application should evolve from a renderer with manual prompt handoff into a genuine AI-assisted production and engineering studio:
- Nemotron is the primary reasoning engine.
- Specialized agents perform auditable engineering and production tasks.
- The Asset Studio makes high-quality, properly licensed assets discoverable and reusable inside the app.
- Blender Python builds and renders rich native scenes rather than relying on primitive-only geometry.
- Deterministic 2D typography protects mathematical accuracy.
- QA agents and human review protect technical quality, visual quality, and source fidelity.
- The user directs the work through one control center and can inspect the plan, changes, tests, assets, previews, and final evidence.

This section defines the target design. Initial R1–R8 runtime foundations are now implemented and regression-tested on `main`; remaining live-provider, target-machine Blender, curated asset-library, rich preview, multimodal QA and owner-acceptance gaps are listed in the R1–R8 implementation checkpoint below.

---

Authoritative branch: `main`

## W0–W7 execution status — 2026-12-25

## Latest repository audit and CI verification — 2026-12-25 (after audio changes)

- Audited authoritative branch `main`; repository default branch is `main`; no other branch was returned by branch search. No open PRs or issues were found.
- Latest HEAD at audit: `ae54ccd792c755a515f8bd508f4d5e14c0a784d5` (`test(audio): match complete loudnorm filter expression`).
- Latest workflow run: [51731527614](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51731527614) — SUCCESS, 3/3 jobs: `production-contract`, `windows-contract`, `svg-ffmpeg-smoke`. Both contract jobs ran 142 unittest tests; the SVG/FFmpeg smoke test passed.
- Immediately preceding failures `51731447994` and `51731425041` were caused by an overly strict test assertion checking for the exact token `loudnorm=I=-16.0:TP=-1.0`, while the correct FFmpeg filter argument includes `:LRA=11.0:print_format=json`. The assertion was corrected to check the filter prefix, and latest run passed on Linux and Windows. This is a test-only correction; the filter implementation was not changed in that fix.
- Audio implementation now includes FFmpeg loudness/true-peak measurement and CLI command `measure-loudness`. The measurement result explicitly stays `NOT_APPROVED`; human listening approval is still mandatory.
- CI scope limitation: current workflow runs contract suites on Linux/Windows and SVG+FFmpeg smoke on Linux. It does not run the full `tests/e2e/test_e2e.py` suite or a real Blender render on hosted CI. These remain explicit acceptance gaps. The latest successful run was on the code HEAD `ae54ccd`; the following commit `014ba1c` changes this roadmap only, so its documentation change does not itself have a new CI run.
- The root has no `README.md`; user-facing setup/how-to-run instructions currently exist in `docs/guides/installation.md` and CLI/operator guides. A concise root README should be added in a future docs batch.
- The three authoritative planning/specification documents remain tracked. No deployment, branch creation, database action, or release action was performed.
- **Current conclusion:** CI is green for code HEAD `ae54ccd` for the configured checks, but product completion is not release-ready. Do not mark W1–W7 complete until phase exit criteria and human/Windows/visual gates are evidenced.


Latest execution is recorded against `main`. Code commit: `8734a348e18ef8fc1f6b9e501190870380d59d3c`; approval tests: `0a559e46d6c8dcc30939f533b13faaf05cbbda68`; CI workflow commit: `9b027f58398bdd4303ba51e11f5eb9db77ae4043`. GitHub Actions run `51729710434` completed SUCCESS: production-contract, windows-contract and svg-ffmpeg-smoke (3/3).

| Wave | Status | Evidence / remaining |
|---|---|---|
| W0 Repository audit | PARTIAL | Main tree, latest commits, workflow, schemas, CLI, renderer/profile modules and acceptance reports inspected. Local toolchain verified: Blender 5.3.1, Inkscape 1.4.4, FFmpeg 9.0.1, ffprobe 9.0.1, Python 3.15.2. Full clean-machine audit remains open. |
| W1 Production JSON + approval gate | PARTIAL / implemented gate | Final render/export CLI commands require schema-valid Production JSON and explicit facts/storyboard approval; audio-bearing manifests also require audio approval. Five regression tests pass in CI. Production approval lifecycle and renderer manifest-to-scene mapping remain open. |
| W2 Eight style renderer adapters | PARTIAL | Eight style profiles exist as shared configuration; all eight produce distinct, valid SVG preview renders (verified locally via style-preview CLI). Shared Blender/SVG renderer infrastructure consumes style palette/materials/lighting/camera directives. Full per-style visual acceptance and distinct geometry remain open. |
| W3 Gemini TTS/audio QA | PARTIAL | Gemini Developer API adapter and deterministic audio timeline/mix tests exist (mocked). Random per-generation key selection, no key-hopping quota policy, SRT/timeline composition, loudness measurement implemented. Live account entitlement/quota, Indonesian voice listening review, LUFS/true-peak measurement and human audio approval remain open (no live API key available in this session). |
| W4 End-to-end pipeline | PARTIAL | Components verified: source import, schema+semantic validation, approval gate, Blender EEVEE render, SVG/Inkscape render, FFmpeg composition/mux, ffprobe validation. Real end-to-end hybrid render produced valid 1920x1080/24fps H.264 MP4 (24 frames). A single automated Production JSON-to-final-video orchestrator command and evidence bundle remain open. |
| W5 Product UI/workflow | NOT COMPLETE | Minimal Tkinter operator shell exists (validate + render + cancel). Integrated GUI/project review experience (project management, import, prompt workspace, JSON editor, storyboard, scene listing, preview, audio controls, retry/resume) remains open. |
| W6 Security/regression | PARTIAL | Path/code/secret checks and CI regression exist; svg_ffmpeg_smoke.py hardened to resolve Inkscape via default path. 194 unit tests pass (1 skipped); e2e tests pass. Adversarial review and stronger executable-script isolation remain open. |
| W7 Acceptance/release | NOT COMPLETE | Local render/audio/visual evidence gathered; Windows user-machine and fresh-machine acceptance, visual review, licensing decisions and final release sign-off remain open. |

## Local execution evidence — 2026-12-25

Verified on the local operator workstation (Windows 11, Python 3.15.2):

- Render tools discovered: Blender 5.3.1 (PATH), Inkscape 1.4.4 (`C:\Program Files\Inkscape\bin\inkscape.exe`), FFmpeg 9.0.1 + ffprobe 9.0.1 (WinGet).
- Full unit suite: `python -m unittest discover -s tests -p "test_*.py"` → **194 tests, OK (1 skipped: symlink not permitted on this runner)**.
- E2E suite: `tests/e2e/test_e2e.py` → **9 tests OK** (project creation, path traversal, prompt composition/validation, Blender EEVEE render, SVG/Inkscape render, FFmpeg composition, style integration, security, frame consistency).
- Feasibility: `tests/feasibility/ffmpeg_validation.py` → PASS (24 frames 1920x1080 H.264/yuv420p, AAC mux, ffprobe valid, ~1.0s).
- Feasibility: `tests/feasibility/renderer_2d_test.py` → PASS (Inkscape 1.4.4, 24 RGBA frames, transparent alpha, exact strings preserved).
- Feasibility: `tests/feasibility/svg_ffmpeg_smoke.py` → PASS (24 frames, H.264/yuv420p composite; now resolves Inkscape via default path when not on PATH).
- Real end-to-end hybrid render: `render-production` with an approved Production JSON (1 shot, blender_3d+svg_2d, 24 frames) → valid MP4 (h264, 1920x1080, yuv420p, 24/1 fps, 24 frames) + render manifest.
- Style gallery: `style-preview` for all 8 profiles → each produces a distinct valid PNG (unique sha256): cinematic_learning_world_3d, illustrated_learning_motion_2d, cinematic_3d_explainer, hybrid_data_storytelling, surreal_digital_world, editorial_kinetic_typography, playful_clay_tactile_3d, voxel_stylized_game_world.

Not performed in this session: live Gemini TTS API call (no local API key), human visual/audio review, clean-machine installation, full Blender Cycles render at production resolution, Kota Numeria pilot.

No live Gemini generation, physical visual review, clean-machine installation or human approval was performed by this execution. Do not infer these from mocked CI. No deployment or database changes were made.

## Uji Produksi O1 — G04-M01 "Kode yang Salah Rak" — 2026-12-25

Sesi uji produksi end-to-end untuk materi `saintmi/cadas-video-production`
`production/chapters/mathematics/sd/g04-m01/outputs/sessions/M01-C1-O1/`.

### Tahap A — Audit aplikasi
- Branch: `main`, working tree bersih, HEAD `7b4a993`
- CLI tersedia: `new-project`, `open-project`, `validate`, `compile-production`,
  `render-production`, `run-production` (orchestrator durable), `export`, audio,
  AI workforce
- Tools: Blender 5.3.1, Inkscape 1.4.4, FFmpeg 9.0.1, ffprobe 9.0.1,
  Python 3.15.2
- New Project directory structure = inisialisasi normal (bukan bug)

### Tahap B — Sumber O1 diimpor (8 file, SHA-256 terverifikasi)
Semua file diunduh dari `raw.githubusercontent.com/saintmi/cadas-video-production/.../M01-C1-O1/`:
- narration-script.md (sha256: 25984f19...e0)
- narration-tts.txt (sha256: 85047a3c...00)
- storyboard.md (sha256: 2f2057f3...1a)
- slide-plan-canva.md (sha256: 1ec8ee1d...32)
- hyperframes-scene-plan.json (sha256: 12b23c77...ae)
- candidate-v4c.manifest.json (sha256: 436a48b1...dd)
- video-checkpoints-v4c.json (sha256: 4da3e5e9...9e)
- narration-charon.asset.json (sha256: 4d489b57...9c)

File usang teridentifikasi: kandidat v4b (hyperframes-scene-plan-candidate-v4b.json,
g04-pilot-preflight-v4b.summary.json) tidak digunakan; v4c adalah kanonik.
`candidate-v4c.manifest.json` status CANDIDATE_HOLD, audio PENDING kredensial.

### Tahap C — Project dan import
- Project `G04-M01-O1-Numeria` dibuat di `D:/projects/G04-M01-O1-Numeria/`
  via `create_project()` + `set_production_direction()`
  (type=hybrid_2d_3d, style=hybrid_data_storytelling, format=landscape_1080p_24)
- 8 sumber diimpor via `Project.add_source()` dengan SHA-256 tercatat
- File sumber tidak dimodifikasi; tidak ada duplikasi import
- Repository URL: https://github.com/saintmi/cadas-video-production

### Tahap D — Production JSON
- Lokasi: `D:/projects/G04-M01-O1-Numeria/blueprint/approved/production-o1.json`
- 11 scene, 25 fakta, 8 sumber, 8 aset
- 8640 frames (0-8639) @ 24 fps = 360 detik target
- visual_layers: ["svg_2d"] untuk semua shot
- approval: facts_approved=true, storyboard_approved=true, audio_approved=false
  (tidak ada audio aktual; kredensi Gemini TTS tidak tersedia lokal)
- 3.286 dan 7.003 sebagai worked example kanonis O1
- 6.080 dan 8.006 (tugas mandiri/transfer) TIDAK dimasukkan ke video

### Tahap E — Validasi berlapis (semua lulus)
1. JSON syntax: valid
2. Production schema: valid (schema=[], semantic=[])
3. Required fields: terpenuhi
4. Referential integrity: semua source_id valid
5. Asset availability: semua aset memiliki source_id yang terdaftar
6. Audio availability: audio_approved=false (tidak ada audio aktual)
7. Scene timing: tidak overlap, frame_end <= output frame_end (8639)
8. Total duration: 8640 frames / 24 fps = 360.0 detik
9. Subtitle timing: tidak ada audio, tidak ada subtitle
10. Academic consistency: semua fakta dari sumber yang dikunci
11. Security validation: tidak ada path traversal, executable code
12. Renderer compatibility: ["svg_2d"] didukung

### Tahap F — Render
- **Test 24-frame**: BERHASIL → MP4 valid (h264, 1920×1080, yuv420p, 24/1 fps,
  24 frames, 1.0 detik) di
  `D:/projects/G04-M01-O1-Numeria/renders/final/G04-M01-O1-test24.mp4`
  (sha256: d8a13388af40cb9351adc6b210c977137dc7b5f4d8cd6442797b01d12ccdb511)
- **Full 8640-frame**: render berjalan di background (PID 15552,
  1505/8640 frame tercapai, ~17%); melebihi timeout sesi 30 menit.
  Output target: `D:/projects/G04-M01-O1-Numeria/renders/final/G04-M01-O1.mp4`

### Tahap G — QA test24 MP4
FFprobe: h264, 1920×1080, yuv420p, 24/1 fps, 24 frames, duration 1.000000s.
Semua stream valid, tidak ada audio (audio_approved=false).

### Tahap H — Regression test
- `python -m unittest discover -s tests -p "test_*.py"` → **201 tests, OK
  (skipped=1)**
- E2E dan feasibility tests sebelumnya: lulus

### Tahap I — Status akhir
- Hasil uji adalah **kandidat**, belum RELEASED/APPROVED
- Human visual review: PENDING
- Human audio approval: NOT_APPLICABLE (tidak ada audio aktual)
- Release approval: NOT_APPROVED
- Live Gemini TTS: tidak dilakukan (tidak ada API key lokal)
- Clean-machine acceptance: belum dilakukan


## 1. Product purpose

Build a local-first application whose primary job is to turn mature concepts and prepared raw materials into **high-quality cinematic videos**. This is a rendering and visual-production studio—not a curriculum authoring system, lesson planner, assessment platform, academic-content generator, or source of subject-matter concepts.

The source of concepts is external. In particular, `saintmi/cadas-video-production` supplies mature thematic concepts, raw material, and any prepared scripts/storyboards/references. The user selects a concept/repository link and brings the relevant source material into this studio. The studio interprets the supplied production brief, prepares visual-production prompts/specifications, builds scenes, renders, composites, validates, and exports the video. It must not recreate CADAS's academic/content-planning responsibilities.

**Primary outcome:** a polished, coherent, technically valid video with deliberate art direction, cinematic 3D where appropriate, precise 2D graphics, consistent motion, and reliable export.

## 2. Product boundary

### In scope
- Local project creation/open/save, source/reference import, manifests and provenance.
- Visual-production brief and reference analysis based on user-supplied concept/material.
- Manual AI prompt workflow: compose, version, copy/export, receive/import, validate, evaluate.
- Eight reusable visual style profiles (Section 4).
- Asset discovery/catalogue/import and manual external asset-generation request packets.
- Blender 3D: environments, objects, camera, lighting, materials, animation and rendering.
- Deterministic 2D: typography, exact text, charts, diagrams, labels and graphic overlays using SVG/Inkscape or an accepted equivalent.
- Shared frame-accurate timeline, compositing, FFmpeg export, preview and technical/visual QA.
- Reproducible local projects and render manifests.

### Explicitly out of scope
- Curriculum design, learning objectives, pedagogy, lesson planning, academic sequencing, question banks, assessments, worksheets, or academic-content QA.
- Replacing or duplicating CADAS's concept development and raw-material preparation.
- Becoming a general-purpose video editor, a new 3D engine, a custom rigging system, or a cloud-rendering service.
- Mandatory paid AI APIs, automatic external uploads, database/login/accounts, or cloud GPU in MVP.

## 3. Source-to-video workflow

1. **Select source concept:** user provides a repository URL (normally a CADAS concept) and/or imports prepared files. Repository links are references; the app must not assume it can access private repositories or fetch content without explicit user action/permission.
2. **Import and inspect:** preserve original files, record hashes and provenance, identify media/data, and distinguish source content from creative interpretation.
3. **Set visual direction:** select one of the eight style profiles and configure production-level visual choices only.
4. **Prepare AI task packet:** the app generates a focused, versioned prompt for a single task using only approved source context and the relevant output contract.
5. **Manual external LLM step:** user copies prompt, manually attaches only selected materials, runs it in an external LLM, and pastes/imports the response. No app-side AI API call is required.
6. **Validate and approve:** parse JSON, validate schema/semantics, preserve exact facts/text, flag ambiguity and obtain user approval.
7. **Build/render:** trusted adapters map declarative production JSON to Blender and deterministic 2D operations; workers use one frame timebase.
8. **Composite/export:** compose image sequences, encode with FFmpeg, generate preview and manifests.
9. **QA/delivery:** run technical, exact-content, continuity and visual checks; user reviews final output.

The studio may help translate a mature source concept into a visual treatment and shot plan. It must not invent or redesign the underlying academic concept.

## 4. Visual style library

The application provides eight profiles sharing common rendering infrastructure. Profiles are visual-direction presets, not separate render engines.

| Profile | Purpose |
|---|---|
| **Cinematic Learning World (3D)** | Priority education profile 1: cinematic, spatial 3D worlds and environments for prepared learning concepts. |
| **Illustrated Learning Motion (2D)** | Priority education profile 2: illustrated 2D scenes, diagrams, typography and motion for prepared learning concepts. |
| **Cinematic 3D Explainer** | General cinematic 3D environments, objects, camera language and animation. |
| **Hybrid Data Storytelling** | 3D visual environment combined with deterministic 2D data graphics. |
| **Surreal Digital World** | Abstract, atmospheric and imaginative digital environments. |
| **Editorial & Kinetic Typography** | Typography-led compositions, titles, transitions and editorial motion. |
| **Playful Clay & Tactile 3D** | Tactile, handcrafted, clay-like 3D visual language. |
| **Voxel & Stylized Game World** | Voxel, low-poly and stylized game-like environments. |

Profiles should define art direction, palette, materials, lighting, camera grammar, motion principles, composition, transition language, typography/graphic treatment, asset guidance and quality checks. Common renderer capabilities should be reused. Retro-Tech/Y2K may be a sub-variation; hand-drawn/doodle treatments may be variants within Illustrated Learning Motion, not additional core profiles.

**Priority:** implement and validate the shared pipeline, with the two education profiles receiving first-class design attention. Do not create eight independent rendering engines.

## 5. Kota Numeria pilot — deliberately after application finalization

Kota Numeria is a **post-finalization pilot project**, not the MVP fixture, not an application feature, and not a prerequisite for building the product.

- Do not begin Kota Numeria production prompts, detailed shot prompts, or its final render while the application is still being built/finalized.
- After the application passes its full product acceptance and is declared final, the user will provide the relevant Kota Numeria repository URL/concept link.
- Only then inspect the supplied source, identify the prepared thematic concept and raw materials, and create production prompts based on that actual repository content.
- Do not infer or fabricate missing Kota Numeria details from memory or generic educational assumptions.
- The pilot validates the finished application against a real prepared concept; it does not expand this repository into academic content design.

Before that pilot, use small **technical renderer fixtures** only: neutral shapes, generic objects, synthetic values and exact-string samples needed to test Blender, 2D graphics, timing, composition and export. These fixtures are not thematic or academic pilot projects.

## 6. Non-negotiable product and governance rules

### Repository and document safety
- Repository: `koenbroto25/cinematic-json-blender-studio`; authoritative branch: `main` only.
- Exactly three authoritative planning/specification documents: this roadmap, `TECHNICAL_ARCHITECTURE.md`, and `BUILD_AND_QA_SPEC.md`.
- These three documents are tracked source files and **must remain committed to Git**. Do not put them in `.gitignore`; ignoring tracked documents is not a protection mechanism and can cause local Git workflows to omit intended changes.
- `.gitignore` is for generated/local-only files (builds, caches, temporary renders, secrets), not authoritative documentation.
- GitHub commits on `main` preserve the approved document history. Laptop deployment/build steps must not use destructive cleanup or force-push. Pull before editing; inspect diffs; commit intentional changes. A normal Git conflict should be resolved, not bypassed.
- No new branch, no destructive reset/checkout/clean, no unrelated repository, no deployment without explicit release approval.
- Update this roadmap after each meaningful implementation batch with evidence, blockers, test/CI IDs and honest status.
- Never claim completion because a file exists or a command was attempted.

### Runtime
- Local-first; project files, assets, caches, frames and exports stay on local storage.
- No database, login, accounts or cloud GPU in MVP.
- Blender is the 3D engine; deterministic 2D graphics are a companion pipeline; FFmpeg is post-production/encoding.
- No arbitrary execution of AI-generated code or imported scripts.
- Report actual hardware and fallback limitations honestly.
- Vercel, if used later, is static UI/distribution only; it does not host Blender or access local GPU.
- No deployment before product acceptance and explicit release approval.

### AI and source integrity
- Manual LLM First: app prepares task-specific, versioned prompts and context; user chooses external LLM, manually attaches selected files, and imports response.
- No app API key, mandatory paid API, automatic upload, or guaranteed external free quota.
- AI may assist visual interpretation, visual treatment, storyboard/shot planning, declarative scene specification and advisory visual QA.
- AI is not the source of truth for names, dates, figures, quotations, facts or source text.
- Preserve exact source strings and provenance; uncertain source content must be flagged, not silently corrected or invented.
- AI returns declarative JSON only. Trusted allowlisted application adapters perform renderer operations.
- No prompt or source file leaves the local app unless the user explicitly chooses to copy/attach it externally.

### Asset and licensing
- Prefer procedural assets and on-demand acquisition over bulk asset collections.
- Maintain lightweight catalogue metadata (source, licence, attribution, format, size, dependencies, checksum and local path); download/import only when needed.
- Track provenance/licence for models, textures, HDRIs, fonts, audio, images, add-ons and code.
- External asset-generation requests are manual prompt packets; do not imply all providers or generations are free.
- Do not bundle assets or binaries with unknown/incompatible rights.

## 7. Progress accounting and verified baseline

- `[ ] PENDING`, `[~] IN PROGRESS`, `[x] DONE`. A test not run is `NOT RUN`, never `PASS`.
- Documentation updates do not count as application implementation.
- Current implementation inventory: substantial W1–W7 components exist in `cinematic_studio/` (CLI, project management, schema validation, manual AI prompt workflow, Blender worker, SVG renderer, timeline/composer, FFmpeg pipeline, QA/security). **Component presence is not phase completion.** Current phase acceptance remains as recorded in W0–W7 table above: W1 partial, W2 incomplete, W3 partial, W4 partial, W5 not complete, W6 partial, W7 not complete. Automated test suites prove only their explicitly exercised contracts; end-to-end product acceptance remains open.
- Historical baseline evidence (35 contract/regression tests and 5 feasibility/integration tests) is retained as historical evidence and must not be interpreted as present-day W1–W7 acceptance. Latest CI evidence is recorded below.
- Existing verified artifacts: Production JSON Schema v1.0.0, semantic validator (hardened), 35 contract + regression tests, 5 feasibility/integration tests (FFmpeg, 2D renderer, Blender EEVEE, Blender Cycles, 2D+3D integration), CLI application (cinematic_studio/), GitHub Actions run 51594905265 (two jobs passed), Windows G0 evidence (Blender 5.2.5 EEVEE+Cycles, Inkscape 1.4.4, FFmpeg 9.0.1, 2D+3D integration).
- Those artifacts demonstrate contract, Linux 2D/encoding feasibility, and Windows renderer feasibility. They do not prove complete application functionality (P1-P5), full style system (P4), or product acceptance (P5-P6).

## 7A. Production standards and AI revision hardening — 2026-12-25

- [x] Added versioned universal production constitution, production-type registry, output-format registry, and eight-style prompt registry under `schemas/production/`.
- [x] Added deterministic layered prompt composition and hashing; manual Kilo Code invocation remains explicit and no model API is called by the app.
- [x] Added style × format prompt composition coverage (8 styles × 3 formats = 24 combinations), plus compatible/incompatible production-type checks.
- [x] Added CLI revision creation and parent/child lineage metadata.
- [x] Exposed layered prompt composition through `compose-layered-prompt`, including optional approved-context/source-reference inputs and an auditable JSON packet output.
- [x] Added CLI integration coverage for generated prompt text, source references, and packet output.
- [x] Hardened run history: a response can only be imported once into a READY/RUNNING run; subsequent changes require a new revision run. Revision notes are preserved exactly, and revision prompts carry the original raw parent response plus validated output and decision.
- [x] Added tests for immutable response history and exact revision lineage.
- [x] Extended GitHub Actions contract jobs to run the production standards matrix on Linux and Windows.
- [x] GitHub Actions run 51721689542: SUCCESS on Linux contract, Windows contract, and SVG/FFmpeg smoke jobs after correcting the revision-lineage test assertion.
- [x] GitHub Actions run 51721813958: SUCCESS on Linux contract, Windows contract, and SVG/FFmpeg smoke jobs, including the layered prompt CLI integration test.
- [x] Added versioned registry of seven visual-production task contracts (visual brief, reference analysis, storyboard/shot plan, scene specification, visual QA advisory, style bible, style adaptation), with allowed/prohibited inputs and outputs, schema identifiers, provenance rules, semantic checks and acceptance rubrics.
- [x] Added strict contract-registry loader and versioned lookup; unknown task IDs/versions fail closed.
- [x] Connected `compose-layered-prompt` to registered task IDs/versions, while retaining custom versioned contract-file support.
- [x] Added CLI integration coverage for selecting a registered task contract.
- [x] Documented the versioned task catalogue and its separation from final Production JSON in `TECHNICAL_ARCHITECTURE.md`.
- [ ] CI for task-contract registry loader, CLI selection and tests: PENDING.
- [ ] Laptop sync and local Windows test suite: NOT RUN.
- [ ] Real Nemotron/Kilo Code acceptance, style visual review, task-specific schema expansion, and renderer/project-config integration: NOT RUN / INCOMPLETE.

## 8. Roadmap phases

### G0 — Technical feasibility gate (before product implementation)
- [x] G0.1 Repository governance and three authoritative docs.
- [x] G0.2 Production JSON Schema v1.0.0 and seven contract tests.
- [x] G0.3 Linux SVG/Inkscape RGBA sequence and FFmpeg smoke test.
- [x] G0.4 GitHub Actions run 51594905265: both existing jobs SUCCESS.
- [x] G0.5 OSS/license desk audit; transitive dependencies, assets/fonts and distribution review pending. Evidence at docs/evidence/dependency-license-audit.md.
- [x] G0.6 Windows runner inventory complete: Windows 11 Pro build 26300, i3-1215U (6c/8t), 12 GB RAM, Intel UHD Graphics 2 GB. Python 3.15.2, Node.js v24.23.0, Git 2.52.0, FFmpeg 9.0.1. Evidence at docs/evidence/windows-environment.md.
- [x] G0.7 Blender 5.2.5 LTS installed on target Windows machine from official source; background render reproducible; EEVEE 24 frames at 1920×1080/24fps; Cycles smoke test at 320×180/8 samples CPU. Evidence at tests/feasibility/blender_eevee_test.py and blender_cycles_test.py.
- [x] G0.8 Same-scene EEVEE vs Cycles benchmark on target hardware: both engines render successfully. EEVEE faster for full 1920×1080; Cycles smoke test only (CPU too slow for full res on i3-1215U).
- [x] G0.9 Blender + 2D frame count, alpha, color and timing interoperability test: 8 Blender frames + 8 SVG frames at 1920×1080/24fps, H.264 MP4, ffprobe_valid=true, no_frame_drift=true. Evidence at tests/feasibility/integration_2d_3d_test.py.
- [x] G0.10 Manual LLM Validation — Claude Multi-Account and Multi-Model: Provider 1 SEMANTIC VALID, Provider 2 SEMANTIC INVALID (scene missing frame range). Validator hardened (None-safe comparisons, file/JSON error handling). 35 regression tests PASS. Criterion 14 = PASS based on user-confirmed acceptance: two Claude accounts, two Claude models, Provider 1 valid, Provider 2 invalid, validator accepts first and rejects second without crash. Evidence at docs/evidence/manual-llm-validation.md and docs/evidence/llm-responses/.
- [x] G0.11 FFmpeg target build/codec/licensing decision: FFmpeg 9.0.1 (gyan.dev build, --enable-gpl --enable-libx264), H.264 encode/probe passed on Windows. Not approved for bundling (GPL-enabled build). Evidence at docs/evidence/dependency-license-audit.md.
- Exit only when required technical feasibility checks are evidenced and unresolved limitations have explicit decisions. Human actions are marked WAITING/NOT RUN, never simulated. G0 hardware-dependent checks: ALL PASS including Criterion 14 (Claude Multi-Account/Multi-Model) = PASS per user-confirmed acceptance.

### P1 — Local project and source intake
- [ ] Local project create/open/save/copy/reopen.
- [ ] Import prepared concepts, source documents, images, video/audio and data files.
- [ ] Optional repository URL/reference field with explicit manual/import workflow and permission boundaries.
- [ ] Immutable originals, hashes, source manifest and provenance.
- [ ] Asset catalogue with metadata/thumbnails; on-demand import, no bulk download.
- [ ] Local job progress, cancellation, logs, recovery and safe paths.
- Exit: a source package can be opened and reproduced locally without database/login/cloud storage.

### P2 — Manual AI Prompt Lab and production contract
- [ ] Task-specific prompt composer, version/hash, copy/export and task history.
- [ ] Manual response paste/import, raw response retention and schema/semantic validation.
- [ ] Prompt evaluation fixtures, acceptance rubric and regression before integration.
- [ ] Production JSON stable IDs, exact strings, provenance, integer-frame timing and allowlisted renderer declarations.
- [ ] Visual brief, reference analysis, storyboard/shot plan, scene specification and advisory visual QA prompts.
- [ ] User approval and uncertainty handling; import external JSON without AI.
- Exit: each AI task has manually accepted examples before it becomes an in-app prompt template.

### P3 — Shared rendering foundation
- [ ] Blender worker and capability detection.
- [ ] 3D scene/object/camera/light/material/animation adapters.
- [ ] Deterministic 2D SVG/Inkscape renderer (or alternative only after benchmark).
- [ ] Shared frame timebase, resolution, color and alpha contract.
- [ ] Render sequences, composition path benchmark, FFmpeg export.
- [ ] Preview/final quality profiles, cache, retry/resume and diagnostics.
- Exit: neutral technical fixture renders as synchronized 2D/3D video reproducibly.

### P4 — Visual style system and assets
- [ ] Implement the eight profiles as reusable configuration/style definitions.
- [ ] Prioritize Cinematic Learning World (3D) and Illustrated Learning Motion (2D).
- [ ] Shared camera, lighting, material, motion, transition, typography and composition components.
- [ ] Procedural asset primitives and on-demand external asset catalogue/import.
- [ ] Style-specific visual QA and cross-shot continuity.
- Exit: style profiles visibly differ while using shared renderer infrastructure.

### P5 — End-to-end application acceptance
- [ ] Source intake → visual direction → manual AI tasks → validated Production JSON.
- [ ] Approved production JSON → Blender + 2D → composition → FFmpeg.
- [ ] Local preview, final export, manifests and QA reports.
- [ ] Exact source text/data, image treatment, timing, reproducibility and failure handling.
- [ ] Fresh project reopen/rerender from approved snapshot.
- Exit: all mandatory application acceptance tests pass on supported target environment.

### P6 — Release readiness and application finalization
- [ ] Fresh-machine Windows setup and local diagnostics.
- [ ] Dependency/security/provenance/licence audit.
- [ ] Performance/resource benchmarks and documented hardware profiles.
- [ ] User documentation and troubleshooting.
- [ ] Full regression/CI and explicit owner acceptance.
- [ ] Release approval; optional Vercel static UI/distribution only.
- Exit: application is declared FINAL by evidence and owner acceptance. No Kota Numeria pilot prompt is produced before this gate.

### P7 — Kota Numeria pilot (post-finalization only)
- [ ] User supplies exact CADAS repository URL/concept link.
- [ ] Inspect that source and identify available raw material/references; do not invent missing content.
- [ ] Create production prompt packets based on the supplied source.
- [ ] Manually test prompts in external LLM(s), evaluate and revise.
- [ ] Import approved Production JSON and render pilot using the finished application.
- [ ] Record visual/technical QA, issues and reusable product improvements.
- Exit: pilot video and QA report accepted. Pilot feedback may inform a separately approved product maintenance release.

## 9. Application acceptance principles

- Source text, figures, names, dates, labels and quotations are preserved exactly where required.
- No invented facts or silent changes; ambiguity is visible and approval-gated.
- Every factual graphic is traceable to source material.
- Original assets remain immutable; transformations and derived assets are declared.
- One rational frame clock; expected frame count/order/duration; no missing, duplicate or corrupt frames.
- Text is legible, within safe areas and not unintentionally occluded.
- 3D and 2D layers have acceptable color/alpha/timing parity.
- Final video metadata and streams match the approved render profile.
- Project reopens and rerenders from the approved production snapshot.
- AI refusal, timeout, truncation and invalid output fail safely.
- No automatic external transmission; explicit user action for external LLM/asset tools.
- Mandatory automated tests and CI pass; artistic review is additional, not a substitute.

## 10. Execution discipline

Parallelize independent analysis and implementation only after interfaces are defined. Serialize writes to shared files and commits to `main`. Before each batch inspect branch/head/tree/status/CI. Preserve existing user changes. Do not force-push or use destructive cleanup. Wait for CI; on failure inspect logs, fix root cause and rerun failed jobs plus affected regression. Update this roadmap with exact SHA, evidence and remaining blockers. Never report 100% without complete evidence.

## 11. Decisions and unresolved proofs

**Decided:** rendering-only product scope; CADAS as source of mature concepts/materials; eight visual profiles; education profiles prioritized; Blender + deterministic 2D + shared timeline + FFmpeg; Manual LLM First; local-first; no database/login/cloud GPU; one repository/branch; three authoritative documents; Kota Numeria pilot only after application finalization and based on a user-supplied repository link.

**Still to prove:** full local application (P1-P5), style-profile quality (P4), end-to-end acceptance (P5), fresh-machine reproducibility (P6). All G0 hardware-dependent checks PASS.

## 12. Changelog

- 2026-12-24: Initial governance and feasibility documentation.
- 2026-12-24: Product boundary reset to rendering-only; CADAS source ownership, eight visual profiles, manual prompt workflow, post-finalization Kota Numeria pilot, and Git documentation safety policy clarified. Existing G0 evidence retained; no application implementation or G0 pass is claimed.
- 2026-12-24: Windows G0 validation marathon completed on target machine (Mybook Pro L3, Windows 11 Pro build 26300, i3-1215U, 12 GB RAM, Intel UHD Graphics). Blender 5.2.5 LTS installed from official source. Inkscape 1.4.4 installed via winget. FFmpeg 9.0.1 verified. EEVEE, Cycles, 2D renderer, FFmpeg, and 2D+3D integration all PASS. JSON schema + semantic validator (35 tests) PASS. CLI application (cinematic_studio/) implemented with W1–W7 workstreams. G0 acceptance gate: ALL criteria PASS including Criterion 14 (Claude Multi-Account/Multi-Model) confirmed by user. .gitignore created to match remote. Local is 5 commits behind origin/main.


## Historical baseline: AI Workforce v1 — Kilo Code mediated single-agent implementation (2026-12-25; SUPERSEDED BY AUTHORITATIVE REVISION ABOVE)

> Historical note: the operating restrictions in this v1 section describe the earlier manual-only baseline. They are superseded by the authoritative Nemotron multi-agent roadmap revision at the beginning of this document. Preserve this section as historical implementation evidence; do not use it to constrain the new design.

### Binding operating decision
- Nemotron is invoked only through the user's existing Kilo Code extension in VS Code. The application must not call Nemotron/NVIDIA/model APIs directly in v1.
- Kilo Code is the user-operated model interface and can access the local workspace subject to its configured permissions. Do not assume undocumented Kilo Code APIs or extension internals.
- No Docker Desktop, local large-model server, cloud GPU, database, login, mandatory paid API, background agent, parallel model calls, or automatic rendering.
- Initial workflow is human-stepped: app prepares task packet; user runs it through Kilo Code/Nemotron; user imports response; app validates; human reviews and approves; only then can the next stage proceed.
- Evaluate direct Nemotron baseline, agent-guided Nemotron, and human review using identical neutral fixtures and rubrics.

### AIW0 — Audit and simulation
- [x] Inspected prompt composer, importer, CLI, production schema, semantic validator, security helpers, fixtures and authoritative product documents on main.
- [x] Identified task/schema mismatch, schema-only prompt hashing, importer edge cases, validator dependency on tests, empty/hard-coded CLI context, and missing approval/stale-state lifecycle.
- [x] Designed mock workflow scenarios. These are simulations, not real Nemotron runs or application test results.
- [ ] Run actual repository tests in a reproducible environment and record exact evidence.

### AIW1 — Contract and workflow foundation
- [ ] Define task-specific JSON contracts for Brief Analysis, Visual Treatment, Storyboard/Shot Plan, Production JSON Build and Production Review. Intermediate tasks must not all return canonical Production JSON.
- [ ] Define common envelope: task_id, task_version, input_references, output, uncertainties, validation_notes, status, correlation_id and provenance.
- [ ] Hash full prompt template, task contract, schema/version, constraints and agent version.
- [ ] Harden importer for malformed/unclosed fences, non-object JSON, truncation, invalid types and oversized responses; errors must never crash workflow.
- [ ] Move SemanticValidator into runtime package; tests must import runtime code, not vice versa.
- [ ] Add local run history, raw response retention, validation, approval decision and stale dependency tracking with atomic writes. No database.
- [ ] Valid output remains REVIEW_REQUIRED until explicit human approval. Upstream edits mark dependent outputs STALE.

### AIW2 — Kilo Code/Nemotron manual integration
- [ ] Generate Kilo Code-ready prompts with task instructions, approved context, output contract, no-code policy and correlation ID.
- [ ] Add response paste/import path with raw response preservation and local validation.
- [ ] Document VS Code workspace procedure; do not rely on undocumented extension APIs.
- [ ] Run one real Brief Analyzer prompt through Kilo Code/Nemotron using a neutral fixture; inspect user-provided response.
- [ ] Compare direct Nemotron and agent-guided Nemotron on same fixture; record quality, validation, corrections and timing where available.

### AIW3 — First in-app agent
- [ ] Implement exactly one Production Assistant, initially Brief Analyzer only.
- [ ] Agent may prepare prompts and process imported responses; no shell, arbitrary tools, generated code execution, renderer operations or autonomous file mutation.
- [ ] Add deterministic checks, manual review, approve/revise/reject, and repeatable fixtures.
- [ ] Expand to Visual Treatment, Storyboard, Production JSON Builder and advisory Reviewer only after prior task acceptance.

### AIW4 — Deferred expansion
- [ ] UI only after CLI/headless workflow and manual evaluations pass.
- [ ] Multi-agent orchestration, LangGraph/OpenBot, concurrency and autonomous scheduling deferred until measured need.
- [ ] Avoid concurrent model and heavy rendering work on target laptop; Docker Desktop is not a dependency.

### Acceptance gates
1. Kilo Code is the only model invocation path in v1.
2. Each task has its own output contract and complete prompt hash.
3. Invalid/incomplete/unsafe responses fail closed without traceback.
4. AI content is declarative data only; no generated code execution.
5. No downstream task or renderer runs before explicit approval.
6. Upstream edits mark dependent outputs stale.
7. Runs and decisions survive restart using local storage.
8. Direct-vs-agent comparison uses identical neutral fixtures.
9. Existing renderer and Production JSON regression remains green.
10. No Docker, cloud GPU, database, login, mandatory paid API, deployment or premature UI expansion.

## Changelog
- 2026-12-25: Revised AI plan per owner. Nemotron is used only through Kilo Code in VS Code. Begin with one human-stepped Production Assistant and Brief Analyzer; contract, importer, runtime validator, approval/stale-state and local history are prerequisites. UI, Docker, multi-agent concurrency and autonomous execution deferred.


## 15. AI Workforce v1 implementation evidence — 2026-12-25

Implemented in `main`: runtime semantic validator moved to `cinematic_studio/core/semantic.py` (legacy test shim retained); Kilo Code-only Brief Analyzer prompt; task contract `schemas/tasks/brief-analysis.schema.json`; robust JSON response importer; local atomic run store with response SHA-256, validation state, explicit human decisions and dependency stale propagation; CLI commands `agent-prepare`, `agent-import`, `agent-decide`; operator guide `docs/AI_WORKFORCE_KILOCODE.md`; AI Workforce regression tests. No model API, Docker, database, cloud GPU, UI or renderer automation added.

CI run `51702141479` on code/workflow SHA `5300ccded3b94d17c5b0be4c0c2426a7534f2035`: all three jobs PASS (`production-contract`, `windows-contract`, `svg-ffmpeg-smoke`). Production and Windows jobs each ran 66 tests, including `tests/test_ai_workforce.py`; SVG/FFmpeg smoke passed 24 frames at 1920×1080/24fps and H.264/yuv420p output. Earlier run `51702014641` exposed one prompt-wording assertion failure; fixed in `bad3b22` and the superseding full run is green. Real Kilo Code/Nemotron evaluation remains NOT RUN until laptop sync and user-run model invocation. AI Workforce v1 repo implementation and CI gates are complete; local model/operator acceptance remains pending.


## 16. Layered Production Standards and Prompt System — 2026-12-25

This workstream is now an explicit prerequisite for expanding the AI Workforce beyond the current Brief Analyzer. The standards are normative; Nemotron/Kilo Code implements and tests them but must not invent or redefine product rules.

### Standards architecture
- [x] Define precedence: Universal Production Constitution → production-type standard → style profile → task contract → approved project context → evaluation rubric.
- [x] Define the universal source-integrity, product-boundary, safety, declarative-output and human-approval rules in the Technical Architecture.
- [x] Define production-type standards for 3D, 2D, hybrid, data/diagram, typography and multi-format outputs.
- [x] Define the required contract fields and IDs for all eight core style profiles.
- [x] Define revision lineage requirements and immutable parent/child behavior.
- [x] Define universal, adversarial, style, format, revision and CI acceptance criteria.
- [ ] Review this standards specification against the complete current implementation and resolve any conflicts before coding.

### Implementation sequence
- [ ] **PS1 — Standards registry:** create machine-readable, versioned Constitution, production-type standards, eight style profiles, compatibility matrix and evaluation rubrics. Preserve existing style IDs/names and renderer behavior.
- [ ] **PS2 — Task contract registry:** add independently versioned task contracts and schemas; retain Brief Analyzer compatibility and keep canonical Production JSON reserved for its builder.
- [ ] **PS3 — Layered Prompt Composer:** compose ordered layers, enforce precedence/compatibility, display layer versions and hash the complete payload.
- [ ] **PS4 — Revision lineage:** add immutable parent/child runs, revision number, parent response hash and exact human note; revise/import/approve only the child. Preserve existing run-history readability.
- [ ] **PS5 — Automated prompt QA:** universal compliance, adversarial fixtures, style/production-type matrix, hash sensitivity and lifecycle tests.
- [ ] **PS6 — Real Nemotron acceptance:** run all supported style/format prompt fixtures manually through Kilo Code on the target laptop; record raw hashes, validation, reviewer notes and decisions. Do not claim mock tests as real model acceptance.
- [ ] **PS7 — Regression and release gate:** full Linux/Windows/renderer CI, CLI checks, local workflow acceptance and owner review.

### Status and evidence discipline
- Documentation standards defined in this commit; implementation status remains NOT STARTED until code and tests exist.
- The previous Brief Analyzer's valid model response was imported and placed in REVIEW_REQUIRED with zero schema errors. A subsequent human REQUEST_REVISION was recorded. Nemotron produced a revised response, but its field structure differed from the current strict Brief Analyzer contract; therefore the revised output is NOT ACCEPTED and must be re-prompted/reformatted against the active task schema.
- Current implementation limitation remains: revision decisions are recorded, but the CLI/store do not yet create a linked revision child run or automatically carry forward the parent prompt, response and human note. Do not treat a manual second Kilo Code response as a completed revision lifecycle.
- The laptop has previously been observed at commit `945122a25d242087e4062202e5040a533b90dbc7`; after these commits, synchronize from `main` before any further local implementation/model testing.


## 17. Prompt standards implementation progress — 2026-12-25

Latest implementation batch is on `main` (current head recorded separately after this update).

### Implemented in this batch
- [x] Added versioned machine-readable Universal Production Constitution registry: `schemas/production/universal-constitution.v1.json`.
- [x] Added production-type registry: `schemas/production/production-types.v1.json`.
- [x] Added technical output-format registry: `schemas/production/output-formats.v1.json` (16:9 landscape, 9:16 portrait, 1:1 square).
- [x] Added all eight versioned style prompt profiles and compatibility metadata: `schemas/production/style-prompt-registry.v1.json`.
- [x] Added runtime loader, compatibility guard, deterministic ordered-layer composer and auditable text renderer: `cinematic_studio/ai/standards.py`.
- [x] Exposed layered composition through `PromptComposer.compose_layered_packet` and `to_layered_text`; legacy Brief Analyzer path remains backward-compatible.
- [x] Added immutable revision child-run creation to `AgentRunStore.create_revision_run`; parent response and decision remain unchanged.
- [x] Added automated tests for all eight profiles, output-format metadata, compatible combinations, incompatible-combination rejection, hash sensitivity, rendered prompt layers, and revision lineage.

### Verification status
- [ ] Local Python test execution on the laptop: NOT RUN after these commits; laptop sync is intentionally deferred until this implementation batch is ready.
- [ ] GitHub Actions CI for the latest implementation commit: NOT DETECTED in the available commit workflow-run/status queries. This is NOT PASS and must be resolved before calling the batch accepted.
- [ ] Real Nemotron/Kilo Code execution for each style/format: NOT RUN.
- [ ] Visual review of style outputs: NOT RUN.
- [ ] CLI revision command and end-to-end revision import/approval flow: NOT IMPLEMENTED; store primitive exists, CLI exposure remains.
- [ ] Style/format-specific task schemas and a complete fixture matrix: PARTIAL; registry and compatibility-level tests exist, but task-specific output schemas and real model evaluation fixtures remain.
- [ ] Integration of selected format/profile into the normal project configuration and renderer pipeline: NOT IMPLEMENTED; the new composer is currently an explicit API, not yet a mandatory production workflow gate.

Do not mark PS1–PS7 complete based on this batch. The next work must add task schemas and a full prompt/format fixture matrix, expose revision through CLI, integrate the selected production type/style/format with project manifests, then run full local and CI regressions. All unrun tests remain NOT RUN.


### Follow-up implementation batch — CLI revision and matrix coverage

- [x] Added `agent-revise --project --run-id --note --output` to create a new manual Kilo Code revision packet from a parent run that has an explicit REQUEST_REVISION decision.
- [x] Revision packet carries forward approved context, constraints, source facts and reference IDs, plus parent response, response checksum and the exact human note.
- [x] Added a full deterministic prompt-composition matrix test: each of the eight core style profiles is composed against each of the three registered output formats (24 combinations).
- [x] Existing compatibility matrix tests reject incompatible production-type/style combinations.
- [ ] Execute local tests and CLI smoke tests after laptop sync: NOT RUN.
- [ ] CI: no workflow run or commit status was returned for latest commit `9e7b6cac4d133c0fa9488a14c057aebe3d68cc48`; this is NOT RUN/NOT DETECTED, not PASS. No workflow-dispatch capability is available through the connected GitHub actions.
- [ ] The new revision command and matrix must be tested on the laptop; fix any failures and rerun full regression before advancing.

### Latest verification update — 2026-12-25

- [x] Registered task-contract lookup is integrated into `compose-layered-prompt`; callers can select a registered task ID/version without supplying a custom contract file.
- [x] CI run `51722269300` on commit `1666d750d4741dda33c7f6864ecd29dc0a6e591c`: **SUCCESS**, all three jobs completed — `production-contract`, `windows-contract`, and `svg-ffmpeg-smoke`.
- [x] Confirmed authoritative `main` HEAD is `1666d750d4741dda33c7f6864ecd29dc0a6e591c`; no later commits were present at the time of this check.
- [ ] Real Nemotron/Kilo Code acceptance remains NOT RUN; this CI run does not represent real-model acceptance.
- [ ] Visual review, dedicated output schemas for all seven task contracts, and integration of selected production type/style/format into the normal project manifest and renderer pipeline remain outstanding.
- [ ] Laptop sync and local Windows execution remain NOT RUN; do not claim local acceptance.
- [ ] Product release/final acceptance remains OPEN. Do not start the Kota Numeria pilot before the product is accepted and the user supplies the exact source URL.

## 18. Task schema, project profile and semantic validation batch — 2026-12-25

### Implemented
- [x] Added dedicated Draft 2020-12 output schemas for all seven intermediate visual-production tasks under `schemas/tasks/` and bound each registry task/version to its schema filename and schema ID.
- [x] Added fail-closed `load_task_schema`: exact registered task/version lookup, filename containment, JSON Schema meta-validation and registry/schema ID matching.
- [x] Registered layered prompt composition now embeds the exact output schema in the task contract layer, so the delivered prompt and layer hash cover the schema.
- [x] Added runtime `TaskOutputValidator` for schema and semantic checks: source-reference closure, unique IDs, valid frame ranges, scene target resolution, registered style IDs and forbidden executable/tool-invocation fields.
- [x] Added `validate-task-output` CLI with actionable parse/validation errors. Valid output remains `REVIEW_REQUIRED` and `NOT_APPROVED`; invalid output is `VALIDATION_FAILED`.
- [x] New project manifests include an additive `production_direction` object with production type, style ID, output format ID and `NOT_APPROVED` status. Legacy `style` remains unchanged for compatibility.
- [x] Added `project-set-production` CLI with registry and compatibility validation.
- [x] `render-blender`, `render-svg` and `export` accept optional `--project` and apply the selected registered output dimensions and frame rate. Without `--project`, existing CLI behavior remains.
- [x] Hardened revision creation to require explicit REQUEST_REVISION decision metadata and retained parent raw response/checksum. Added multi-generation lineage and stale-descendant tests.
- [x] Updated `TECHNICAL_ARCHITECTURE.md` and `BUILD_AND_QA_SPEC.md` with implemented behavior and remaining manual acceptance boundaries.

### CI evidence
- [x] CI run `51723614346` (task schema registry/loader tests): SUCCESS, all three jobs.
- [x] CI run `51723717229` (project output profile renderer resolution): SUCCESS, all three jobs.
- [x] CI run `51723912942` (multi-generation revision lineage): SUCCESS, all three jobs.
- [x] CI run `51724093751` on code SHA `1e9c825da85e741f7cf47ffc6cb437b1ae96d762`: SUCCESS — Linux production contract, Windows contract and SVG/FFmpeg smoke.

### Remaining acceptance gates — not complete
- [ ] Style IDs are persisted and prompt-governed, but full profile-specific renderer adapters (materials, lighting, camera, illustration grammar, transitions and typography) are not yet proven end-to-end. All eight styles still require rendered visual fixtures and human visual acceptance.
- [ ] Full adversarial evaluation matrix across every task (prompt injection, fabricated citations, exact text, contradictory sources, unsafe paths, network instructions and approval bypass) remains incomplete. Current semantic checks are a baseline, not full adversarial acceptance.
- [ ] Real Nemotron/Kilo Code execution and human review are NOT RUN. These require the user's synchronized laptop and observed raw responses; CI cannot substitute.
- [ ] Fresh-machine/local Windows operation, actual Blender/Inkscape hardware render QA and performance checks remain NOT RUN in this session.
- [ ] End-to-end source intake → approved task outputs → canonical Production JSON → Blender/SVG → FFmpeg delivery acceptance remains OPEN.
- [ ] Product release remains NOT ACCEPTED. No deployment and no Kota Numeria pilot.

The code batch above is CI-green, but the application must not be declared 100% finalized until the remaining visual, local hardware, real-model and owner-approval gates are evidenced.
## 19. Local narration and audio contract — 2026-12-25

### Implemented in repository
- [x] Selected Piper local neural TTS as the default narration adapter to preserve local-first operation. No hosted TTS API, app-side network request, API key or automatic model download.
- [x] Added `cinematic_studio/audio/narration.py` with local executable/model checks, WAV validation, duration/sample-rate/channel metadata and SHA-256 provenance for both script and audio.
- [x] Added `narrate` CLI for approved UTF-8 text + user-supplied local Piper ONNX voice model, and optional provenance manifest output.
- [x] Added `mux-audio` CLI using the existing FFmpeg audio muxer for one reviewed audio track.
- [x] Extended final Production JSON with optional narration, music-bed, sound-effect and mix contracts plus explicit `audio_approved` gate.
- [x] Extended semantic validation to reject duplicate audio cue IDs, unresolved audio assets, invalid/out-of-output frame ranges, and audio approval while any cue is not approved.
- [x] Added mocked narration tests and audio schema/semantic tests.
- [x] Added `docs/NARRATION_AUDIO_WORKFLOW.md` and updated architecture/QA specifications.

### Audio acceptance still open
- [ ] Real Piper runtime and voice model execution on Windows: NOT RUN.
- [ ] Indonesian voice quality/pronunciation and any other required languages: NOT REVIEWED. Voice availability and licensing depend on the selected model; the operator must inspect its licence.
- [ ] Multi-track mix, voice/music ducking, loudness normalization, true-peak measurement and audio preview: NOT IMPLEMENTED.
- [ ] Real narration/video sync, listening and human approval: NOT RUN.

This implementation answers the narration-engine question with Piper as the default local TTS adapter, not as an assertion that a real voice has already been rendered or accepted.
## 20. Gemini TTS integration from the user's CADAS Voice Studio — 2026-12-25

- [x] Audited `saintmi/cadas-voice-studio` (`main`) and identified its Gemini TTS Interactions adapter, 2 listed model IDs, 30 voice options, numbered credential slots through 152, duplicate detection, normal TTS, SRT voiceover, WAV timeline composition and human QA workflow.
- [x] Adapted Gemini server-side client and model/voice catalog into `cinematic_studio/audio/`.
- [x] Added environment parser for `GOOGLE_API_KEY_1`–`GOOGLE_API_KEY_152` and `GEMINI_API_KEYS_JSON`; exposes only slot numbers and duplicate metadata, never secret values.
- [x] Added explicit slot selection and no-key-hopping quota failure policy.
- [x] Added SRT parser/grouping and timeline WAV composition preserving timestamp positions and long pauses.
- [x] Added CLI commands `list-tts-options`, `gemini-narrate`, `gemini-voiceover` and `.env.example` containing placeholders only.
- [x] Added mocked API tests and added suite to Linux/Windows contract CI.
- [ ] Real laptop `.env` import and real Google API call: NOT RUN. The user-owned `.env` stays on laptop and has not been read or copied here.
- [ ] Real Indonesian voice outputs, pronunciation/tone review, project quotas and account/model availability: NOT RUN.
- [ ] Multi-track music/effect mixing and objective loudness/true-peak validation: not yet complete.

The selected CADAS Voice Studio source repository was not modified; GitHub access there is read-only. The studio repository now contains an adapted, independently tested implementation.

### Audio mix follow-up
- [x] Added narration-first audio mixing with optional music side-chain ducking and limiting, surfaced as `mix-audio`.
- [ ] Real Windows filter availability, loudness/true-peak analysis and human listening QA remain NOT RUN.
- [x] Added opt-in local `.env` loader for the Gemini CLI, preserving existing shell environment by default and exposing no key values.
- [ ] User workstation `.env` validation, account ownership/quota confirmation, and a real Indonesian sample generation remain manual NOT RUN gates.
## 21. Gemini GenerateContent compatibility and CI acceptance — 2026-12-25

- [x] Corrected Gemini 3.8 TTS REST invocation to documented `generateContent` rather than the unsupported Interactions API path.
- [x] Corrected response extraction to `candidates[].content.parts[].inlineData.data`; PCM responses are wrapped as WAV at 24 kHz mono, per the official single-speaker TTS format guidance.
- [x] Updated mocks to assert current documented request schema, exact transcript, model ID, voice selection and audio response extraction.
- [x] Removed raw provider response body content from user-facing exceptions to reduce accidental disclosure risk.
- [x] CI run `51727349421` for code SHA `49efde0533a1b...`: SUCCESS, all 3 jobs (production-contract, windows-contract, svg-ffmpeg-smoke).
- [x] Updated narration workflow and technical/QA specs with GenerateContent API compatibility and real model entitlement caveat.
- [ ] Real account/key entitlement, live Gemini call, Indonesian pronunciation and human audio review: NOT RUN. These require the user's local environment and an enabled project with documented Gemini TTS API access.

Google API reference used for compatibility: https://docs.cloud.google.com/gemini/platform/models/text-to-speech .


## W1–W7 hardening follow-up — 2026-12-25

Additional implementation on `main`:
- Added deterministic SVG style-preview adapters for all eight registered style IDs and a `style-preview` CLI command. These are art-direction previews only; they are not complete animated 2D/3D renderer adapters and do not establish visual acceptance.
- Fixed hybrid style layer reporting so `hybrid_data_storytelling` correctly reports both Blender 3D and SVG 2D layers.
- Hardened project path validation against absolute paths, NUL bytes, parent traversal and symlink escape.
- Fixed FFmpeg image-sequence export: output dimensions are normalized with scale/pad, overwrite flag is placed before the output target, invalid dimensions are rejected, and empty/missing output is detected with SHA-256 evidence.
- Added regression tests for style preview uniqueness, hybrid layers, path confinement and FFmpeg export; Windows and Linux contract suites now include these tests.

Final CI for implementation commit `2e587274ef9c4ca3860ec9e077fbdbedbd34a658` completed SUCCESS: `production-contract`, `windows-contract`, and `svg-ffmpeg-smoke` all passed in run `51730595849`. Remaining non-CI acceptance includes full 3D style scene adapters, actual eight-style render gallery, production manifest-to-scene compiler, end-to-end orchestration, GUI, live Gemini TTS and human audio/visual review, clean-machine installation, and adversarial security review. Do not mark W1–W7 closed until these gates are evidenced.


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


## Final execution checkpoint — 2026-12-25

- Latest code verification run: [51735720335](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51735720335), commit `6d2137b9fd056bf22f6ab9e133dbef0942e93c37`, **SUCCESS 3/3 jobs**.
- Linux contract job: PASS, including Production compiler, SVG security and project lifecycle hardening tests.
- Windows contract job: PASS, including Production compiler, SVG security and project lifecycle hardening tests.
- SVG/FFmpeg smoke job: PASS.
- Current branch HEAD may be ahead of this tested code SHA by documentation-only commit(s); no source-code changes were made after the tested code commit in this checkpoint.

### Acceptance conclusion

Wave 1 remains PARTIAL (project/source intake hardening and contract foundations implemented; real Gemini/operator acceptance remains open). Wave 2 remains PARTIAL (deterministic Production JSON compiler and hardened SVG ingestion implemented; production renderer adapters consuming RenderPlan and full eight-style rendered gallery remain open). Wave 3 NOT COMPLETE (no single integrated source-to-final-video orchestrator). Wave 4 PARTIAL (CI green on Linux and Windows for configured contracts and SVG/FFmpeg smoke; full E2E, real Blender, live TTS, visual/audio and physical-device acceptance remain open). Wave 5 NOT COMPLETE (clean-machine acceptance, license decisions, packaging and owner sign-off remain open).

The successful CI result is not a release approval. Do not claim 100% completion or release readiness.


## Execution checkpoint — SVG production runner

- Implemented a deterministic Production JSON → SVG frame sequence → FFmpeg MP4 path for approved **SVG-only** shots.
- Added frame coverage/overlap checks, exact fact-label rendering, provenance manifest, and explicit pending audio/visual/release states.
- Mixed/Blender shots fail closed; the Blender production adapter and cross-backend orchestration remain open.
- CLI: `render-production-svg` (see README).
- CI run for current implementation: [51736220623](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51736220623) — pending at time of this update.
 

## W1–W5 implementation checkpoint — 2026-12-25 (supersedes earlier checkpoints)

This checkpoint records the current implementation direction on main. The
latest source commit at the time of writing is expected to be confirmed by the
CI run linked from the final session report; a commit is not accepted until
that run completes.

### New implementation in this batch

- W1: project source import now streams in 1 MiB chunks, hashes while copying,
  fsyncs a temporary file, checks the source did not change during intake,
  and atomically promotes the copy before writing provenance metadata.
- W2: added a trusted declarative Blender adapter. The Blender Python template
  is application-owned; validated plan values are passed as base64-encoded JSON
  data, never executed as AI-generated code. Blender frames are signature-
  checked and exact frame counts are required.
- W2/W3: added SVG base + Blender RGBA + SVG overlay composition. The unified
  render runner checks timeline coverage and refuses unsupported reference
  image layers rather than silently dropping them.
- W3: added the unified CLI command render-production for approved SVG-only,
  Blender-only, and hybrid shots, plus optional muxing of an already-reviewed
  WAV when the manifest carries audio_approved=true.
- W4: added cross-platform contract tests for the Blender adapter, hybrid
  orchestration, Blender output freshness/frame integrity, CLI and install
  metadata. CI still does not execute Blender itself on hosted runners.
- W5: added pyproject metadata and an editable source-checkout install command,
  a third-party NOTICE, and a refreshed installation guide. This is not a
  standalone wheel, installer, signed binary or release package.

### Current W1–W5 status

| Wave | Status | Evidence now available | Remaining exit gates |
|---|---|---|---|
| W1 Foundations | PARTIAL | Atomic project persistence, streaming source import, provenance, schema/semantic validation, human approval gate, audio contracts | Full project copy/reopen/recovery; real Gemini/local voice workflow; operator acceptance |
| W2 Rendering | PARTIAL | Deterministic compiler, SVG renderer, trusted Blender scene adapter, three-layer compositor, frame coverage checks | Actual Blender EEVEE/Cycles renders from production manifests; full style-specific scene grammar; eight-style visual gallery |
| W3 Integration | PARTIAL | Unified render-production CLI from approved manifest to MP4; optional approved WAV mux; provenance manifest | Complete source import → prompt → response review → Production JSON lifecycle; audio generation/mix/QA automation; cancel/resume |
| W4 Acceptance | PARTIAL | Linux/Windows contract tests and Linux SVG/FFmpeg smoke; mock integration tests distinguish themselves from real rendering | Full Blender render on target Windows; physical visual/audio review; real TTS; clean-machine and adversarial acceptance |
| W5 Release | PARTIAL | Editable install metadata, console entry point, installation guide, third-party notice, no-binary-bundling policy | Project licence selection, dependency lock/SBOM, standalone packaging, clean-machine install, owner release signoff |

### Strict limitations

- Mock Blender worker tests prove adapter contracts only. They do not prove a
  real Blender executable rendered the new generated scene template.
- CI's Inkscape/FFmpeg smoke is a renderer feasibility check, not eight-style
  visual acceptance.
- A supplied WAV is muxed only after explicit audio approval. The application
  does not claim it generated or human-reviewed that WAV.
- The project licence remains unselected. Third-party tools are not bundled.
- No deployment, release, Kota Numeria pilot, external provider call, or
  human acceptance is implied by this implementation checkpoint.


## W5 desktop operator shell — 2026-12-25

- Added an optional Tkinter desktop shell with Production JSON validation,
  read-only approval-gate inspection, path selection, render launch, output
  log display and process cancellation.
- The shell invokes the existing CLI with a distinct argv list and shell=False;
  it never evaluates imported code or edits approval flags.
- Cancellation is process termination only; resumable checkpoints and
  percentage-level render progress are not implemented.
- The GUI entry point is registered as cinematic-studio-gui. CI compiles the
  UI module and tests argv construction without requiring a graphical display.
- W5 remains PARTIAL: GUI workflow is a thin operator shell, not a full
  storyboard editor, preview/review workspace or packaged desktop installer.


## Style-directed Blender scene baseline — 2026-12-25

- Blender scene generation now reads the registered style profile's ID,
  materials, lighting, camera grammar and motion principles.
- The trusted template selects allowlisted procedural hero geometry for
  voxel, clay, surreal, cinematic explainer and hybrid styles; it also varies
  camera placement, material roughness/metallic response and basic motion.
- Regression coverage verifies all registered profile definitions can be
  encoded into the trusted scene template.
- This is a style-aware procedural baseline. The eight-style gallery, nuanced
  animation/material treatment and human visual acceptance remain OPEN.


## Source/tool discovery hardening — 2026-12-25

- Source intake enforces the 1 GiB cap while streaming, not only from the
  initial file stat, and cleans up partial temporary copies on failure.
- Blender and Inkscape executable resolution now checks explicit environment
  overrides, PATH discovery, then legacy Windows fallback paths.
- Added cross-platform tests for executable resolution and source-copy limit
  behavior is enforced in the streaming loop.


## Latest verified CI — 2026-12-25

- Run [51738966533](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51738966533), code SHA `2f0e402d3b4788d09bc3d8cb8e53abac2f57e01d`: **SUCCESS, 3/3 jobs**.
- Linux production-contract: **182 tests PASS**.
- Windows production-contract: **182 tests PASS**.
- Linux Inkscape/FFmpeg SVG smoke: PASS.
- Editable install, console CLI, desktop UI syntax compile and all selected contract tests pass on both OS jobs.
- This is still not real Blender render acceptance: the Blender adapter/worker are mocked in CI. Target-workstation EEVEE/Cycles and eight-style visual acceptance remain open.
- W1–W5 remain PARTIAL, not DONE. Release status remains NOT READY.


## Gemini credential selection update — 2026-12-25

- Changed `gemini-narrate` and `gemini-voiceover` so each new generation selects one configured unique API-key slot using Python's cryptographically secure `secrets.choice`.
- The chosen credential remains fixed for the whole generation, including SRT duration retry. Quota/network/provider failures stop the job; there is no mid-job key hopping.
- `--credential-slot N` remains an optional diagnostic override. Omitting it enables random selection. Duplicate slots and placeholders are excluded by the existing key inspection logic.
- Added regression tests for duplicate exclusion, per-invocation selection, and empty configuration. GitHub Actions validation is pending for the implementation commits; no live Gemini request was made and no real audio acceptance is claimed.


## Local Windows regression follow-up — 2026-12-25

- User workstation ran the focused Gemini random-selection suite: **3/3 PASS**. CLI help confirmed both Gemini generation commands expose `--credential-slot` as optional.
- Full local regression run: **194 tests, 2 failures/errors, 1 skipped**. Failures were stale end-to-end expectations: task ID `D` is no longer a registered prompt task (current supported task is `BRIEF_ANALYSIS`), and Blender test pinned exact version `5.2.5` despite installed Blender `5.3.1`.
- Updated `tests/e2e/test_e2e.py` to use `BRIEF_ANALYSIS` and validate the supported Blender 5.x version format instead of a hard-coded patch version. This does not claim render success; rerun on the Windows workstation is required to verify the actual EEVEE render and full suite.
- No production Gemini API request was made. No deployment/release action was performed.


## Windows regression follow-up — 2026-12-25 (schema packet correction)

- Latest user-run workstation result: focused Gemini random-selection tests **3/3 PASS**; full suite **194 tests**, with the real Blender EEVEE render E2E now **PASS**, FFmpeg composition E2E **PASS**, SVG/Inkscape E2E **PASS**, and one remaining failure in the prompt packet assertion. One symlink security test was skipped because the runner disallows symlink creation.
- The remaining mismatch exposed a contract naming bug: `schema_version` was populated with the JSON Schema `$id` URI. Corrected the packet to report the task schema version (`1.0.0`) in `schema_version`, and expose the URI separately as `schema_id`. Updated the E2E assertions to check both fields.
- Fix commits: `b5850cfbdeae7cd7d0a0f09001c6ef257da83be8` (packet fields) and `20441e4645fcd25da3cb5573f2cf523b8e56392d` (regression assertion).
- **Verification status for this correction: NOT RUN on the workstation yet.** The full suite is not declared green until the user pulls these commits and reruns it. Gemini live API/TTS remains untested; no credentials or secret values were requested or exposed.
- No deployment, release, or Kota Numeria pilot was performed or authorized.


## Windows full-regression and CI checkpoint — 2026-12-25

- User workstation pulled through roadmap commit `02db12e`; focused prompt/schema E2E test: **PASS**.
- Full Windows unittest discovery: **194 tests, OK, 1 skipped**, duration 60.885 seconds. The skipped symlink-escape test reports that symlink creation is not permitted on this runner.
- Real workstation E2E checks in the uploaded log: Blender EEVEE render **PASS**; FFmpeg composition **PASS**; SVG/Inkscape render **PASS**; path traversal/security E2E **PASS**; prompt/schema E2E **PASS**.
- GitHub Actions run [51749851039](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51749851039), triggered for test commit `20441e4645fcd25da3cb5573f2cf523b8e56392d`: **SUCCESS, 3/3 jobs** (`production-contract`, `windows-contract`, `svg-ffmpeg-smoke`).
- CI scope remains narrower than local discovery: the two contract jobs execute the selected contract/regression list, while the smoke job covers SVG/FFmpeg. The full 194-test discovery and actual Blender EEVEE render are evidenced by the user's local Windows log, not by hosted CI.
- This closes the immediate regression blocker for the prompt packet/schema correction. It does **not** close product acceptance: all-eight-style visual gallery and human review, complete integrated workflow, live Gemini TTS and listening review, clean-machine install, adversarial acceptance, licensing/packaging and owner release approval remain open.
- Gemini API/TTS was not live-tested in this checkpoint. No secret values were exposed. No deployment, release or Kota Numeria pilot was performed.

## Repository audit reconciliation — 2026-12-25 (Nemotron handoff)

Authoritative GitHub state verified after the Nemotron handoff:
- main HEAD: ca79c111cab289c1e40c32791ebc8649a4a55586. This is one commit ahead of 1c109a82984afd43f00a0f277dd05ecf49110f42 and changes only MASTER_ROADMAP.md, BUILD_AND_QA_SPEC.md and tests/feasibility/svg_ffmpeg_smoke.py.
- GitHub Actions run 51757524398: SUCCESS, 3/3 jobs (production-contract, windows-contract, svg-ffmpeg-smoke). Contract jobs run configured selected unittest lists; this is not the complete 194-test local discovery suite and does not constitute hosted real Blender EEVEE/Cycles or live Gemini TTS acceptance.
- Operator-reported Windows workstation evidence: 194 tests, 1 skipped; 9 E2E tests; Blender EEVEE hybrid render, SVG/Inkscape, FFmpeg and style-preview evidence as detailed above. These are local operator results, not independently rerun by this GitHub audit.

### Reconciled product status

| Workstream | Status | Remaining acceptance |
|---|---|---|
| A Rendering | PARTIAL | Human visual review of eight styles and hybrid output; production-resolution Cycles; full style-specific visual acceptance. |
| B Audio | PARTIAL | Live Gemini TTS with locally configured credentials, real audio listening and approval. Mocked tests are not live provider evidence. |
| C Orchestration | PARTIAL | No single complete source-to-final-video orchestrator has been evidenced. Existing render-production is a render pipeline, not the entire manual LLM/source lifecycle. |
| D Desktop GUI | NOT COMPLETE | Minimal validation/render/cancel shell only; project management, source import, JSON editing, storyboard, preview, audio controls and retry/resume remain. |
| E Security/QA/Packaging | PARTIAL | Regression and baseline security tests exist; adversarial review, clean-machine install and packaging acceptance remain. |

W0–W7 remain incomplete as shown in the earlier status table. This reconciliation supersedes older historical status statements where they conflict with the latest operator evidence. Do not mark the product final or release-ready. No deployment, release, or Kota Numeria pilot is authorized.

## Post-sync Windows regression confirmation — 2026-12-25

- User synchronized workstation `D:\\cinematic-json-blender-studio` to `main`; local HEAD and `origin/main` both equal `9f7adc4fc3a709232711af29cfa5559d879286c1`.
- Immediately after sync, full unittest discovery completed: **194 tests, OK, 1 skipped**, 28.747 seconds.
- E2E suite completed: **9 tests, OK**, 20.882 seconds, including Blender EEVEE, FFmpeg composition, frame consistency, project/source import, prompt/schema, path traversal/security, style-profile integration and SVG/Inkscape.
- The HTTP 429 `ResourceWarning` appeared in the test output but did not fail the suite. It is a mocked quota/error-path test artifact; it is not evidence of live Gemini TTS.
- Existing untracked `brief-analysis-response.json` was preserved and not staged or modified.
- This confirms the documented regression baseline on the synchronized workstation. It does not close the complete orchestration, full GUI, live Gemini/audio listening, visual acceptance, Cycles production benchmark, packaging or release gates.


## Durable orchestrator and desktop workspace implementation — 2026-12-25

Implemented on GitHub main after the post-sync Windows regression checkpoint:
- Added `cinematic_studio/renderers/orchestrator.py` and `run-production` CLI command. It validates approved Production JSON before renderer startup, persists job/attempt state, records source and output SHA-256, uses isolated attempt directories, writes atomic state updates, prevents concurrent runs with OS advisory locks, and atomically promotes a completed MP4.
- Retry uses `--resume --job-id UUID` for FAILED/CANCELLED/RUNNING jobs only when the Production JSON hash and output destination still match. A retry starts a new attempt directory; it does not reuse partial frames. A killed process releases the OS lock; the next run can mark its unfinished attempt INTERRUPTED and retry.
- Added `--inspect-job UUID` for state inspection.
- Expanded Tkinter workspace with project create/open, source import and source manifest listing, Production JSON load/edit/save/validate, orchestrator launch, job UUID display, progress/event log, cancel and retry controls. The UI does not grant approvals or execute AI-provided code.
- Added tests for orchestration success/provenance, retry, interrupted-process recovery, source-integrity refusal, job-ID traversal and safe GUI argv construction. CI now includes orchestrator tests and Python compilation on Linux and Windows.

### Current scope boundary
- The LLM handoff remains a human-operated stage: existing `agent-prepare`, `agent-import`, and `agent-decide` commands are not replaced by automatic model calls. The orchestrator begins from an already approved Production JSON.
- Resume is safe retry from a fresh attempt, not frame-level continuation inside Blender/FFmpeg. The manifest preserves prior attempts and checkpoints.
- GUI source/project/JSON/render workflow is implemented; native storyboard timeline editing, interactive scene preview, audio waveform editing and human visual/audio acceptance remain outside this slice.
- Live Gemini TTS, visual gallery review, listening review, production Cycles benchmark, clean-machine packaging and release approval remain open. Overall product is not declared final.


## Desktop handoff and audio controls — 2026-12-25

- The project tab now exposes the manual LLM lifecycle already supported by the CLI: prepare a Brief Analyzer prompt, show its run UUID, import a saved response, and record human APPROVE / REQUEST_REVISION / REJECT decisions. It does not call Kilo Code/Nemotron or send user content to an external model itself.
- The render tab can invoke the existing Gemini TTS CLI using a locally selected optional .env file; the adapter randomly selects one unique configured credential for a generation and does not display key values. Generated WAV remains unapproved. The UI can open a WAV in the system player for operator listening; only the human decides approval.
- CI run 51761012587 on GUI/audio implementation SHA fccb080: SUCCESS, 3/3 jobs (Linux production contract, Windows contract, SVG/FFmpeg smoke). This validates selected tests and Python syntax only; it does not launch the GUI or make a live Gemini request.

 
## R0 architecture-lock remediation — 2026-12-25
- Verified R0 baseline commit `7b91cd38b8af75ba400af0b27a924c7a77986103` and GitHub Actions run `51808893536` (3/3 jobs SUCCESS).
- Remediated task-scope directory prefix confusion by comparing path components, with positive descendant and negative sibling-prefix tests.
- Locked provider, agent/task, ToolGateway, review, asset/scene and durable persistence interface boundaries in `TECHNICAL_ARCHITECTURE.md`.
- Updated `BUILD_AND_QA_SPEC.md` with explicit R0/R1–R3 evidence boundaries.
- This remediation does not activate Nemotron or a multi-agent runtime. R1 is next and remains dependent on current NVIDIA NIM endpoint/model verification and owner-controlled credentials.
- Final R0 status is gated on CI for this remediation and owner acceptance of the architecture/security contracts. No deployment or release is authorized.


## R1–R8 implementation checkpoint — 2026-12-25 (FOUNDATIONS IMPLEMENTED; ACCEPTANCE OPEN)

The following implementation foundations have been committed to the single `main` branch:

- **R1 — Nemotron provider:** `cinematic_studio/ai/nemotron.py` adds an HTTPS NVIDIA NIM/OpenAI-compatible adapter, environment or optional OS-keyring credential references, exact model-list probe, rejection of local/private endpoint targets, bounded prompt/output, JSON-object parsing, normalized errors, retry ceilings, usage capture and a secret-free `nemotron-probe` CLI report and Control Center probe action that require structured-output and tool-calling capability. Offline contract tests are in `tests/test_nemotron_provider.py`. A live NIM call, exact model entitlement, capability probe, tool-call support and real quota behavior are **not yet verified**.
- **R2 — Orchestrator:** `cinematic_studio/ai/orchestrator.py` validates task envelopes and DAGs, schedules bounded concurrent waves, persists mission/run state, gates dependent tasks on owner approval, requires explicit approval before sending non-empty project context, supports owner cancellation of queued/review-held tasks, cooperatively discards in-flight results when dependencies become stale, invalidates already-approved descendants, propagates blocked state transitively independent of task ordering, and rejects malformed or unsafe model proposals before owner review. The underlying HTTP request is not interrupted. In-flight HTTP cancellation and full crash-resume semantics remain open.
- **R3 — ToolGateway:** `cinematic_studio/ai/tool_gateway.py` implements scoped reads, validated single-file unified-diff proposals, one-use desktop-host-issued, action/resource-scoped owner grants, atomic patch application/rollback with preimage/postimage hashes, stale-target rejection, registered test profiles and declarative Blender scene validation. OS-level process isolation and broader adversarial filesystem tests remain open.
- **R4 — Asset Studio:** `cinematic_studio/assets/catalog.py` implements a local-only catalog, metadata preview, licence gating, SHA-256 verification, safe ZIP staging, quarantine and owner-approved installation with rollback if the manifest/catalog commit fails. Asset categories and metadata are restricted to approved non-hazardous classes; unrestricted model/prop marketplaces are not integrated. Assets are not bundled offline; interactive 3D thumbnails, richer material workflows and broader format validation remain open.
- **R5 — Blender Scene Composer:** `cinematic_studio/renderers/asset_scene_composer.py` resolves version-pinned project assets and verifies their hashes before generating a fixed trusted `bpy` scene script. It currently supports GLB/GLTF, FBX, OBJ and blend imports plus basic transform animation and camera/light setup; Blender auto-run scripts are disabled for imported .blend assets and output paths are injected as escaped Python literals. Rig/action retargeting, rich camera/light presets, full material dependency graphs and a real target-machine render proof remain open.
- **R6 — Visual QA:** `cinematic_studio/qa/render_quality.py` inspects PNG count/format/dimensions, uniform/duplicate frames, creates contact sheets, probes video metadata with ffprobe and maps findings to bounded repair proposals. It does not yet perform Nemotron vision review, audio listening review or automatic repair.
- **R7 — Agent Control Center:** `cinematic_studio/ui/control_center.py` and the desktop UI expose agent registry, mission/task monitor, local safe-category asset search/metadata preview, local file/folder staging, one-use desktop-issued approval grants for asset staging/install and patch apply/rollback, full scrollable patch-diff review bound to a proposal digest, mission import, explicit hosted dispatch, and owner task review/cancel/stale controls. A rendered 3D asset preview and full visual review surface remain open.
- **R8 — Acceptance ledger:** `cinematic_studio/qa/acceptance.py` and `cinematic-studio acceptance-report` provide hash-bound evidence records and a fail-closed gate report. The ledger cannot self-approve final release.

CI now separates R1–R2, R3–R4, R5–R6 and R7–R8 test groups on Linux and Windows, alongside the existing production regression suite. The active Actions run must pass before this checkpoint is considered regression-verified. No live Nemotron inference or real Blender asset-driven render is claimed. The application is **not finalized**, and no release/deployment/pilot is authorized by this checkpoint.


## 2026-12-26 implementation continuation

Additional implementation now committed on `main`:

- **R2:** persisted run IDs are written before provider dispatch; interrupted running tasks are reconciled on service startup, dependency-invalid work remains blocked, and restart retries are bounded to three attempts.
- **R4/R7:** four original CC0 OBJ starter assets are bundled as package data. The desktop Control Center provides a one-action, offline install flow through metadata registration, checksum verification, staging and owner approval.
- **R5:** Blender scene composition saves `scene.blend`, packs external image data, records project/scene/asset provenance and resolves EEVEE engine aliases across Blender versions.
- **R6:** video QA now checks required audio presence, audio/video duration mismatch and start-time offset. Human visual and listening review remains mandatory.
- **R8:** Linux real-Blender and Windows native-project smoke workflows are available; their current run status is tracked in GitHub Actions rather than inferred from the workflow definition.

Release remains **NOT ACCEPTED** until the latest Blender smoke workflows pass, live Nemotron is probed with an authorized NVIDIA credential, and the target Windows workstation completes the actual EEVEE/GPU, asset, playback, visual and audio acceptance checks. No deployment or release authorization is implied by these code changes.


### CI closure evidence — 2026-12-26

- G0 #417 PASS on `db4d62b8a2a52874bb4b23fac7f1345851987758`: production, Windows and SVG/FFmpeg contracts.
- Blender native #33 PASS on `1474e1f0b5cf95224ed72b5872ee1415f1b671d1`: Linux EEVEE asset/render/save/reopen/technical-QA smoke and Windows Blender native save/reopen smoke.
- The generated `.blend`, rendered frames, contact sheet and JSON report are retained in the run artifacts linked from `docs/reports/FINAL_ACCEPTANCE_REPORT.md`.

The next workstation session is an acceptance run, not a coding prerequisite: confirm the installed Blender executable and GPU driver, run the local EEVEE smoke, inspect output visually and audibly, then run the live Nemotron probe with the owner's NVIDIA NIM configuration. Release remains blocked until these gates and owner sign-off are complete.

### Asset preview continuation

Installed and checksum-verified assets can now be opened in the local Blender GUI from Asset Studio. The launcher disables automatic script execution and supports OBJ, GLB/GLTF, FBX and native BLEND previews. This is an external Blender preview, not an embedded in-app viewport; an embedded viewport remains a future UX enhancement.

### Rigged character asset continuation

The desktop Control Center now has **Generate Rigged Character**. It invokes a bundled, application-owned Blender Python generator to create a CC0 humanoid armature, bone-weighted mesh and walk-cycle action, then registers, checksums, stages and installs the native `.blend` asset. The scene composer imports native BLEND objects/actions and applies transforms only to imported hierarchy roots, preserving rig relationships. CI smoke now exercises this generation/import path; motion quality still needs human creative review.


### Final repository validation — 2026-12-26

- G0 #439 PASS on `502801c3316d9ee163eaed2d21bca1b3bb6604dc`: production, Windows and SVG/FFmpeg contracts.
- Blender native #48 PASS on the same SHA: Linux Blender 5.0.1 full EEVEE asset/rig/scene/save/reopen QA; Windows Blender 5.3.0 rig generation and native save/reopen.
- Evidence artifacts and remaining acceptance gates are recorded in `docs/reports/FINAL_ACCEPTANCE_REPORT.md`.

Repository implementation is ready for the owner workstation acceptance session. It is not release-accepted until the NVIDIA NIM live probe, OS-level sandbox decision, target laptop GPU/EEVEE run, human visual/audio review and owner sign-off are complete.


## Current acceptance status override — 2026-12-26

This dated override supersedes the R1–R8 status bullets above where they conflict with later implementation and CI evidence:

- **R2:** startup reconciliation of interrupted agent tasks is implemented with a maximum of three retries. In-flight network requests are still cooperative/discard-on-stale; hard HTTP interruption is not claimed.
- **R4:** four original CC0 OBJ starter assets are bundled and installed offline through the existing metadata, checksum, quarantine/staging and owner-approval path.
- **R5:** rigged character generation, walk-cycle action, native BLEND object/action import, hierarchy-root transform handling, packed editable scene save and provenance are implemented. Linux real-Blender and Windows native save/reopen CI passed in Blender Native #48.
- **R6:** technical QA includes audio presence and A/V timing checks. Human visual/audio approval remains mandatory.
- **R7:** installed assets can be opened in external Blender with automatic script execution disabled; this is not an embedded viewport.
- **R8:** CI and evidence artifacts are recorded, but the ledger cannot approve its own final release.

**Latest shared implementation SHA:** `502801c3316d9ee163eaed2d21bca1b3bb6604dc`. G0 #439 and Blender Native #48 both passed on that SHA. Remaining owner acceptance gates: live Nemotron, OS-level process sandbox, target Windows workstation GPU/EEVEE, human visual/audio/animation review, and owner sign-off. No release/deployment is authorized.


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

## Browser production pilot — implementation checkpoint 2026-12-26

A first protected browser surface has been added on `main`: FastAPI accepts canonical Production JSON, applies schema + semantic validation and explicit human-approval checks, then hands the manifest to the existing durable `ProductionOrchestrator`. The browser can submit a render, poll job state and download a verified MP4 after success. Docker Compose provides a portable single-node packaging path with a persistent workspace volume.

**This is a single-node pilot foundation, not hosted multi-user production.** The executor and queue are process-local; only one render may run at a time. Do not scale replicas or use ephemeral serverless storage. Remaining milestones before public production: durable distributed queue, account identity/tenant isolation, managed database and object storage, per-job worker isolation, renderer-version-pinned image, GPU scheduling/quotas, resumable asset uploads, live Nemotron server-side workflows, HTTPS/secret-manager deployment, and real cloud Blender end-to-end acceptance. No cloud provider or paid service has been selected or activated.


## Browser production pilot — parallel hardening checkpoint (2026-12-26)

**Implementation on `main`:** `5d176a63558bda3125c0c533118d3182faab99cc`.

### Completed in this session
- Browser job intake now releases its bounded render slot if workspace directory creation, manifest persistence, or executor submission fails. The source manifest is persisted before dispatch.
- Browser API tests now cover successful approved-manifest acceptance/persistence and the disk-write failure path, in addition to authentication, contract rejection, approval gating, request-size limits and invalid job IDs.
- The authenticated capabilities endpoint probes Blender, FFmpeg and Inkscape with bounded five-second version checks and reports availability/version without disclosing the absolute workspace path.
- G0 now builds the browser Docker image and checks that Blender, FFmpeg and Inkscape executables are present in the resulting image.
- Prior checkpoint CI remains green: G0 #520 passed 3/3 jobs and Blender Native passed 2/2 jobs on `3af1753abcdc68463b3250bc25f8b4781e2860b0`.

### Latest validation — do not overstate
- G0 #521 on the current implementation checkpoint was still running at the time this roadmap update was prepared. Linux production-contract regression had completed successfully; SVG/FFmpeg smoke had completed successfully; Windows contract and browser-container image build were still running.
- Docker image build is a packaging/executable-presence check only. It does **not** prove that the apt-provided Blender version matches the desktop release target, that GPU rendering is available, or that a browser-submitted project produces a valid MP4.
- No cloud provider, external database, distributed queue, object-storage account, paid resource, deployment, or public endpoint has been activated.
- The browser pilot remains a single-node, single-render-worker foundation. It is not multi-user production and must not be horizontally scaled or deployed on ephemeral storage.

### Next parallel implementation design
Run these workstreams concurrently behind stable interfaces, with integration gates at the end:

1. **Durable job control plane:** define a persistent job ledger and idempotent state transitions; add a durable queue/worker protocol, lease expiry, crash recovery, bounded retries, cancellation and job event history. Keep the existing ProductionOrchestrator as the render execution contract.
2. **Identity and authorization:** replace the shared bearer-token pilot with managed OIDC identity, project ownership, role checks, tenant-scoped job reads/downloads, CSRF/origin protections and audit events. No user may access another user's manifest, logs or output.
3. **Asset transfer and storage:** add resumable, size-limited asset upload, content hashing, MIME/signature validation, quarantine, object-storage adapter and signed download URLs. Keep filesystem storage as a local development adapter.
4. **Isolated render workers:** separate API and worker containers; enforce per-job workspace isolation, process/resource limits, read-only base filesystem, network-deny-by-default, renderer allowlists, cleanup and worker health reporting. Keep Windows execution fail-closed until a supported OS sandbox is proven.
5. **Studio UX and production workflow:** evolve the current JSON submission surface into project/library management, scene/timeline editing, asset selection, approval checkpoints, job progress, preview/contact sheets and verified MP4 delivery. Do not label the JSON form as a complete visual editor.
6. **Nemotron agent services:** connect the existing provider/agent contracts to server-side approved workflows for brief analysis, storyboard proposals, asset discovery and render QA. Require explicit context approval, structured tool proposals, usage budgets, human approval and a live NVIDIA NIM credential probe; never execute raw model output.
7. **Release and infrastructure acceptance:** pin and record Blender/FFmpeg/Inkscape versions, build a reproducible image, add storage/queue integration tests, secrets and HTTPS configuration, operational monitoring, backup/restore, cost limits, then execute browser-to-Blender-to-MP4 end-to-end acceptance on the selected provider.

**Dependency order:** workstreams 1–4 establish secure production infrastructure; workstream 5 can develop against mocked APIs in parallel; workstream 6 integrates against the same governed job/asset interfaces; workstream 7 is the final acceptance lane. Provider selection and credentials are required only when the owner is ready for hosted deployment. Release remains **BLOCKED / NOT ACCEPTED** until real hosted render evidence and owner acceptance exist.


## Durable browser job control plane — 2026-12-26

**Current implementation checkpoint:** branch `main`, code commit `6fcc100a85f766d06e142899cd9cfe6c83ef29b8` (subsequent roadmap/documentation commit will record the final session head).

### Implemented
- Replaced the API's process-local render executor with a durable SQLite job queue stored under the shared persistent workspace volume.
- Added atomic queue claims using `BEGIN IMMEDIATE`, WAL journaling, FULL synchronous commits, a bounded busy timeout, and a maximum of eight active/queued jobs.
- Added a separate `render-worker` service in Docker Compose. The API and worker share the same named persistent volume; the worker invokes the existing ProductionOrchestrator and Blender/SVG/FFmpeg pipeline.
- Added worker-start recovery for RUNNING queue claims. Existing orchestration state is resumed through the supported `resume=True` path, preserving the orchestrator's job lock and fresh isolated render-attempt behavior.
- Added authenticated recent-job history to the API and browser UI.
- Added unit tests for queue persistence, atomic claims, concurrent claims, queue bounds, completion persistence, worker restart recovery, resume behavior, and worker exception handling.
- Updated pilot operations documentation: exactly one worker replica is supported; this SQLite design is durable single-node queueing, not a horizontally scalable distributed queue.

### Validation status
- The preceding browser pilot checkpoint G0 #521 passed 4/4 jobs; Blender Native passed 2/2 jobs on commit `c96998ec9bbcf1f10c5417e3bdbdc75926d9e6bb`.
- Queue/worker implementation CI exposed an import-time storage initialization bug in the first attempt. It was corrected by moving worker storage initialization into `main()`; the later production-contract and Windows contract runs passed on commit `9e835bd9310a4dbfdad135764cd1c89724acb9a9`.
- The job-history commit's Linux production-contract job passed on `2192f75e81984428b0ae5cb1fd53c6c6b8e20143`. Its other CI jobs were still active at the time of this update.
- Current G0 run [#51932723329](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51932723329) for `6fcc100a85f766d06e142899cd9cfe6c83ef29b8` is still in progress. Do not mark the latest commit fully green until all jobs complete.
- Docker image build is not a render acceptance test. No cloud deployment or browser-to-real-MP4 end-to-end test has been performed.

### Remaining gaps in this workstream
- No user cancellation endpoint or cooperative worker cancellation yet.
- No bounded automatic retry policy for failed render jobs; only interrupted RUNNING job recovery is implemented.
- No worker heartbeat/health record, lease expiry or multi-worker concurrency support.
- No tenant/user ownership; shared bearer token still exposes a shared pilot workspace.
- SQLite queue is intended for one host and one worker; do not scale replicas or mount the same SQLite WAL volume across multiple hosts.

### Next parallel wave
1. **Identity/security:** OIDC, project ownership, per-user job authorization, CSRF/origin validation, audit events and download authorization.
2. **Asset pipeline:** safe upload staging, MIME/signature verification, SHA-256 content addressing, asset manifests, filesystem/object-store adapter and signed downloads.
3. **Worker isolation:** per-job workspace, process/resource limits, network-deny policy, worker health, cancellation, bounded retries and recovery tests. Maintain fail-closed behavior for unsupported Windows sandboxing.
4. **Browser Studio UX:** project list/create, job history, scene/timeline authoring, asset library, approval review and progress/event display. Keep the JSON manifest view as an advanced/import path, not the whole visual editor.
5. **Nemotron services:** governed server-side brief/storyboard/asset/QA agents, structured proposals, usage limits, approved context only, and live NIM probe when authorized credentials are available.
6. **Release acceptance:** renderer version pinning, image SBOM/licence review, secrets/HTTPS, backup/restore, observability and real browser-to-Blender-to-MP4 acceptance on a selected cloud provider.

**Release status: BLOCKED / NOT ACCEPTED.** No provider, cloud resource, paid service or public deployment has been activated.


## Job lifecycle extension — cancellation and queue schema migration (2026-12-26)

- Added authenticated `POST /api/jobs/{job_id}/cancel` for queued jobs. The cancellation is an atomic state transition in SQLite; the pending manifest is removed only after the queue confirms the job was still QUEUED.
- Running jobs are deliberately not force-killed through the API. They return HTTP 409; safe cooperative process cancellation and descendant cleanup remain a worker-isolation workstream.
- Browser UI now exposes a queued-job cancellation action.
- Queue schema migration upgrades existing pilot SQLite ledgers to include the terminal `CANCELLED` state while preserving prior job records. Recent-job listing omits internal error strings.
- Tests cover queued cancellation, running-job rejection, atomic claim-vs-cancel behavior, schema migration, and the existing durable queue/worker recovery paths.
- The first migration test fixture collided with the test's already-created database; this was found in G0 logs and corrected by isolating the legacy database fixture. G0 for the corrected current commit [#51933192625](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51933192625) is queued at the time of this note. Do not mark cancellation/migration CI green until it completes.

**Next parallel work:** (1) add OIDC/project ownership and per-job access controls, (2) implement secure asset upload/quarantine and storage adapters, (3) complete worker heartbeat, lease/cancellation/retry/resource isolation, (4) expand visual Studio project/scene/timeline UX, and (5) integrate Nemotron agents through the governed project/asset/job interfaces. Keep the current one-host/one-worker SQLite constraint until a managed queue is selected and tested.


## End-of-session validation snapshot — 2026-12-26

- Latest code-focused G0 run [#51933192625](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51933192625), SHA `a66985b9d5fa197d7da3bf385719d43efecff94c`: Linux production-contract (including browser API, SQLite migration, queue and worker tests) **PASS**; Windows contract **PASS**; SVG/FFmpeg smoke **PASS**. The Docker image build was still running when this snapshot was taken.
- The initial SQLite migration test failure was a test-fixture collision, not a production migration failure. The fixture was isolated into its own legacy workspace, and the corrected Linux test step passed.
- Prior code checkpoint [#51932723329](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51932723329) passed G0 4/4; job-history checkpoint [#51932661044](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51932661044) passed G0 4/4.
- Current documentation head after this snapshot is subject to its own G0 and Blender Native runs; queued/running status must be checked before calling the exact latest SHA green.
- The product remains a single-host pilot. No public deployment, live Nemotron inference, cloud provider, managed identity, external object storage, or real browser-to-MP4 cloud acceptance is claimed.

---

## Parallel implementation checkpoint — 2026-12-26

This section records the active execution wave. It does not supersede the product requirements above and does not authorize deployment or release.

### Execution policy
- Work only on `main`; no additional branches, releases, deployment, paid infrastructure, or external service activation.
- Keep implementation slices independently testable. Do not claim a lane is complete from architecture notes, mocks, or documentation.
- Parallelize read-only analysis and independent test/design work; serialize changes to shared contracts and files.
- The API, durable queue, worker, Asset Catalog, Nemotron runtime, and browser UI must converge on one project/job/asset identity model.

### Lane status and concrete exit gates

| Lane | Current evidence | Remaining implementation / exit gate | Status |
|---|---|---|---|
| A — Security & multi-user | Browser API currently uses one shared bearer token; no per-user identity or tenant ownership enforcement. ToolGateway has scoped agent permissions. | Add OIDC provider adapter, verified identity/session mapping, project ownership, per-project/job authorization, tenant isolation tests, CSRF/origin policy where cookie sessions are used, and security review. Never treat a shared API token as multi-user authentication. | IN_PROGRESS |
| B — Asset pipeline | Local AssetCatalog supports metadata validation, quarantine, archive path checks, SHA-256 verification, owner-gated installation, and project asset manifest. | Define storage interface and local adapter first; add optional S3-compatible adapter only behind explicit configuration, signed upload/download flow, size/type limits, checksum verification after transfer, quarantine lifecycle and failure cleanup tests. No bucket/service is provisioned in this wave. | IN_PROGRESS |
| C — Worker reliability | SQLite queue, separate Compose worker, atomic claims, restart recovery, and queued cancellation exist. New lease owner/heartbeat fields, worker heartbeats, stale lease recovery and tests were added in commits `3ef83e0`, `240db66`, `ea148d2`, and periodic stale-lease recovery in `0b344f3`. | Validate schema migration on old databases, concurrent claims, heartbeat expiry, worker termination during render, bounded retry semantics, cancellation boundaries, and process/resource limits. Confirm CI before marking PASS. | IN_PROGRESS |
| D — Browser Studio UX | Browser page supports Production JSON submission, status polling, recent job history, queued cancellation, and MP4 download. | Build project list/create/open, scene/shot editor against stable project contracts, asset browser, timeline editing, preview/contact-sheet UI, and accessible responsive interaction. Keep mock API fixtures until backend contracts are ready. | IN_PROGRESS |
| E — Nemotron agents | Nemotron provider, agent contracts, specialist orchestration, ToolGateway, run-state tracking, and desktop Control Center foundations exist. | Prove live NIM only with owner-supplied credentials and explicit opt-in; implement browser/API agent run records, scoped context selection, real specialist task execution, independent QA/security review, usage budgets, and human approval. No credentials or paid inference activated. | IN_PROGRESS |

### Integration contract sequence
1. Establish project identity and ownership boundaries (A).
2. Define project-scoped asset metadata and storage interface (B).
3. Bind durable render/agent jobs to project ID, owner ID, idempotency key and auditable state (C/E).
4. Expose versioned project/asset/job APIs to the browser workspace (D).
5. Run an end-to-end acceptance fixture: create project → add verified asset → compose approved scene → submit render → worker creates native Blender output → QA evidence → MP4 download.

### Latest worker lease implementation evidence
- `3ef83e09d40b0740be66adb70eaff2d4af3aed83`: SQLite worker identity and heartbeat columns; stale lease recovery.
- `240db669c4543db6643240a19908dd5aab1e74fb5`: worker heartbeat loop and owner-bound completion.
- `ea148d280fd24ac951277e426b88320a700ae0c8`: heartbeat ownership, active lease, and stale recovery tests.
- `0b344f3bdf0b48ceb13132893deb7d3c80ad7810`: periodic recovery scan so leases that expire after worker startup are eventually reclaimed.
- CI runs triggered for these commits must be inspected individually. No PASS status is assigned here until their conclusions are SUCCESS and relevant job logs are checked.

### Release boundary
The product remains a local-first engineering build and is NOT approved for public multi-user production. No OIDC provider, object storage bucket, hosting service, paid model inference, deployment, or public release is enabled by this checkpoint.

## P0 — worker lease and CI stabilization — 2026-12-26

**Implementation checkpoint on `main`:** `e32a0b3a59ca3173ddcd13f0453715b4e9b23668` (G0 #549 SUCCESS, all 4 jobs passed).

### Changes applied
- Corrected `test_worker_restart_recovers_running_job`: it now first asserts that a fresh heartbeat is not recovered, then explicitly ages the heartbeat to model a process that died. The test therefore validates lease expiry rather than assuming every RUNNING job is abandoned.
- Moved `ProductionOrchestrator` construction inside `execute_job`'s protected try/finally lifecycle. Constructor failures now mark the owned job FAILED and always signal/join the heartbeat thread. The join bound is 12 seconds, longer than the SQLite connection's 10-second busy timeout, so a heartbeat blocked on that configured timeout gets a chance to exit cleanly.
- Heartbeat now retries transient `sqlite3.OperationalError` failures with bounded exponential backoff (1s, 2s, up to 5s), rather than silently terminating at the first temporary SQLite lock error.
- Added worker tests for constructor-failure cleanup and transient SQLite heartbeat retry.

### Validation gates
- G0 #549 for exact implementation HEAD `e32a0b3a59ca3173ddcd13f0453715b4e9b23668`: **SUCCESS, 4/4 jobs** — `production-contract`, `windows-contract`, `svg-ffmpeg-smoke`, and `browser-container-build`.
- `production-contract` and `windows-contract` both passed the R1–R8 and production regression test steps, including the worker lease/recovery tests. Browser container build and bundled Blender/FFmpeg/Inkscape executable checks passed.
- Blender Native Integration Smoke on the preceding P0 code checkpoint also passed on Linux and Windows.
- Existing concurrency and stale-lease tests remain part of the regression suite.
- The lease timeout remains 120 seconds and recovery scan interval remains 30 seconds. This is a single-host/single-worker design; this P0 change does not claim distributed queue safety.
- If heartbeat ownership is actually lost (heartbeat returns false), the worker logs the loss and owner-bound completion prevents that worker from terminalizing a lease now owned by another worker. Cooperative interruption of an already-running Blender render is still a separate worker-cancellation/fencing gate; do not claim hard cancellation is implemented.

**P0 status: PASS — implementation and CI validation complete.** The worker lease stabilization scope is accepted for the current single-host/single-worker architecture. Known boundary: heartbeat-loss logging plus owner-bound terminalization does not forcibly interrupt an in-progress Blender render; cooperative process cancellation/fencing remains a separate follow-up gate. No deployment, release, additional branch, paid service, or live Nemotron inference is authorized.


## Cooperative RUNNING job cancellation — implementation checkpoint

- Browser API cancellation now handles QUEUED and RUNNING jobs. QUEUED cancellation remains atomic; RUNNING cancellation persists a cancel_requested flag in SQLite and returns CANCEL_REQUESTED.
- Worker polls the durable request under its current worker identity, signals the cooperative Blender process cancellation event, and records CANCELLED only while it still owns the lease. Lease loss remains separate and never permits stale-worker finalization.
- Job inspection surfaces CANCEL_REQUESTED while the durable queue row remains RUNNING; browser polling continues until a terminal result.
- SQLite startup migration adds cancel_requested with a false default to existing queue ledgers. Existing queue migration behavior is preserved.
- Regression coverage added for owner-scoped cancellation polling, durable RUNNING cancellation, worker cancellation completion, and API acceptance of RUNNING cancellation.
- Windows cancellation regression test now uses the platform-available termination signal constant.
- CI must pass Linux production-contract, Windows contract, SVG/FFmpeg smoke, and browser-container build for this exact checkpoint before P0 cancellation is marked complete. This remains a single-host/single-worker pilot; authentication is still a shared bearer token.


## P1 — local identity, project ownership and API isolation — 2026-12-26

Implementation checkpoint: bearer identity registry and project/job authorization are implemented on main; CI is the acceptance gate before P1 is marked PASS.

### Implemented
- Added web_api/identity.py with principals, hashed access-token registry, one-time token issuance, revocation, project ownership and admin/user roles.
- The configured CINEMATIC_API_TOKEN remains a bootstrap administrator credential for compatibility. New user tokens are random, returned once, and stored only as SHA-256 digests. Admin-only API routes issue and revoke user tokens.
- Added /api/auth/me and project list/create endpoints. Users can list only their own active projects.
- Added owner_id and project_id to durable render jobs, including migration defaults for existing jobs (bootstrap-admin / default).
- Job submission requires an owned project for user principals; the bootstrap admin retains the default project compatibility path.
- Job listing is filtered by principal and optional project. Inspect, cancel, and download conceal jobs not owned by the caller (404); administrators retain support access.
- Browser workspace now has a project selector and sends X-Project-ID with project-scoped job operations.
- Added API regression coverage for user isolation, cross-user job inspection/cancellation, cross-project submission denial, role restrictions, token revocation, and queue filtering.

### Security boundaries and remaining release gates
- This is a local-first bearer-token identity adapter, not a hosted OIDC login. Token provisioning is administrator-controlled; no OAuth provider, public sign-up, password login, cookies, or external identity service is activated.
- Project membership/sharing and per-project roles are not implemented; project access is owner-only plus administrator.
- Existing legacy jobs migrate to the bootstrap administrator's default project. Operators must review legacy records before issuing user access.
- P1 may be marked PASS only after G0 Linux/Windows, browser-container build and all new negative authorization tests pass for the exact commit. Do not describe this pilot as public multi-user production-ready.
- No deployment, paid service, external identity provider, or live Nemotron inference is enabled.


### P1 validation result — 2026-12-26

**P1 local identity and owner/project isolation: PASS for the local-first single-node pilot.** The exact implementation checkpoint `16e37a5a9834c30257109be2ff993709ef180369` passed G0 #584 with all four jobs successful: production-contract, windows-contract, SVG/FFmpeg smoke, and browser-container build. The production contract run passed the Browser API contract suite and existing regression suite; the new tests cover token revocation, admin-only token management, owner/project filtering, cross-user denial, and mandatory project context for user job operations.

This PASS does not mean hosted OIDC, project sharing/membership, distributed workers, or public multi-user production readiness. The bootstrap administrator bearer token remains the recovery/provisioning path; user principals use separately issued, revocable tokens. Do not deploy or enable external identity services without explicit approval.


## Architecture decision — private shared-login product direction (2026-12-26)

**This decision supersedes the earlier P1 local identity / project ownership / token registry section above.**

Cinematic JSON Blender Studio is a private, single-team production application, not a public SaaS product. Do not spend engineering capacity on public-user identity, tenant administration, project membership, OIDC, or per-user token issuance.

### Accepted access model
- One shared team username and password, configured only through local environment variables CINEMATIC_USERNAME and CINEMATIC_PASSWORD.
- Browser/API login uses HTTP Basic credentials; credentials are held in the active tab and are not stored in project files.
- No public sign-up, account registry, admin token management, OIDC, user roles, or project ownership UI.
- All authenticated team members share the same project/job workspace and render history.
- Keep the service on localhost or a trusted private network. Do not expose Basic authentication over public unencrypted HTTP; use a private HTTPS reverse proxy for remote team access.
- Legacy owner/project columns in SQLite queue files are compatibility metadata only, not active multi-tenant authorization.

### Production-first finalization order
1. Production JSON compiler: schema/semantic validation, deterministic scene and shot compilation, timebase and source/fact integrity.
2. Blender Native Engine: Python-driven scene creation, real asset import, camera, lights, materials, animation, native .blend save/reopen, EEVEE/Cycles render.
3. Asset Studio: bundled starter assets, metadata, licensing evidence, checksum verification, staging and installation.
4. Render orchestration: durable queue, one-worker lease, progress, cancellation, recovery, isolated attempts and output integrity.
5. Audio/post-production: narration input, subtitle timing, FFmpeg composition, audio/video synchronization and playable MP4.
6. Production UX: brief/manifest intake, preview, queue status, contact sheet, render review and download.
7. Nemotron agents: optional configured AI assistance with bounded tools, explicit approvals and deterministic fallbacks. No live inference is claimed without owner-supplied credentials and a real provider test.
8. Final acceptance: a real multi-shot project on the target Windows workstation, .blend reopen, EEVEE/Cycles frames, MP4 playback, audio/video QA and human visual review.

### Current evidence and unresolved gates
- Latest G0 #586: SUCCESS, all four jobs (production contract, Windows contract, SVG/FFmpeg smoke, browser container build).
- Latest Blender Native #86: SUCCESS on Linux and Windows. Linux rendered two EEVEE frames, generated a contact sheet, saved/reopened .blend; Windows saved/reopened .blend and verified the rigged starter character.
- Windows hosted runner explicitly did not render because no supported render device was available. Target Windows EEVEE/GPU rendering remains a local acceptance gate.
- Linux smoke marks technical QA as review_required; human visual review remains required.
- Latest CI does not prove a full project-specific production MP4, live Nemotron inference, live Gemini TTS, clean-machine setup, or owner acceptance.
- Do not label the product 100% complete until every mandatory target-workstation and human acceptance gate is evidenced. Never fabricate a render, screenshot, playback, provider call, or visual review.

### Execution policy
- Work only on GitHub main; no branches, deployment, release, paid infrastructure or external service activation without explicit approval.
- Prioritize production engine and end-to-end evidence over account administration.
- Report the exact commit and CI runs for each accepted implementation slice.


## Finalization checkpoint — shared login and Blender-to-MP4 evidence (2026-12-26)

### Implemented on main
- Replaced bearer-token identity registry with one shared team username/password configured by CINEMATIC_USERNAME and CINEMATIC_PASSWORD.
- Removed IdentityStore and the project/token administration endpoints and UI.
- All authenticated team members now share the same job queue and render history.
- Docker Compose binds the web API to localhost by default. Remote team access must use a trusted private network and HTTPS reverse proxy.
- Blender production shots now save an editable native scene.blend file and report its SHA-256; missing native project output fails the render contract.
- Added an actual production E2E smoke from approved Production JSON through Blender EEVEE, SVG overlay, FFmpeg H.264 MP4, FFprobe verification, and native .blend reopen.

### Verified CI
- G0 #51952047140: PASS, all 4 jobs successful on implementation checkpoint 789769739870b4fa2877fed238222cb8107be80b9. This includes Linux and Windows API/production contracts, production regression suite, SVG/FFmpeg smoke, and browser container build.
- Blender Native #51951792450: PASS, 2/2 jobs on 6d78251a46fb71b9df96458b658d80c6621fae5f. Linux evidence includes actual Blender 5.0.1 EEVEE rendering, an editable .blend saved and reopened, and a two-frame 320x180 24fps H.264 MP4 validated by FFprobe. Windows CI confirms Blender installation and native project save/reopen; it does not render because the hosted Windows runner has no supported render device.
- Linux Blender artifact includes the MP4, native project, contact sheet and JSON evidence. The technical visual QA status remains review_required and requires human review.

### Remaining gates — do not mark 100% yet
- Run the full approved multi-shot production on the target Windows workstation with its installed Blender/GPU, including a realistic duration/resolution render and final MP4 playback.
- Integrate the Asset Studio catalog and verified installed assets into the Production JSON shot pipeline. Current Production JSON E2E proves the procedural Blender scene path; the separate Asset Scene Composer smoke proves asset import, but they are not yet one end-to-end asset-bound workflow.
- Perform human visual, animation and audio review; confirm asset licence/attribution decisions; complete offline project reopen and target-machine resource benchmark.
- Run a live NVIDIA NIM/Nemotron capability and task test only after the owner configures credentials locally. No live inference is claimed by CI.
- Record the owner's final release acceptance. Automated tests must not forge human or owner approval.

This checkpoint is a verified engineering milestone, not a declaration of 100% product acceptance. No deployment or release was performed.

---

## 2026-12-26 — Browser Asset Scene Mapping Integration

**Status: implemented on `main`; CI verification pending for the final integration commit.**

The Asset Scene Composer is now reachable through the normal browser submission and durable worker path. Users no longer need to call `render_approved_production()` or `ProductionOrchestrator.run()` directly from Python to bind an installed project asset to a Blender shot.

### User workflow

1. Paste the human-approved Production JSON in the private browser workspace.
2. Click **Muat shot & aset project**. The workspace reads Blender shot IDs from the Production JSON and lists installed, licence-checked assets from the matching local project catalog.
3. Select a Blender shot and an installed asset, then click **Pasangkan aset ke shot**. The workspace creates a declarative Blender scene mapping with the shot frame range, project ID, output timebase/resolution, asset binding checksum, object transform, camera, and light defaults.
4. Review or edit the generated JSON mapping, then submit the job. An empty mapping remains valid and preserves the existing procedural-render path.

### Integration and safety

- `GET /api/projects/{project_id}/assets` returns only installed assets also present in the project asset manifest. It exposes the manifest binding hash needed by the scene contract.
- `POST /api/jobs` remains backward-compatible with raw Production JSON. The browser may submit an envelope containing `production` and `asset_scenes`; unknown envelope keys, non-object mappings, oversized mappings, unknown/non-Blender shot IDs, mismatched project IDs, and unresolved/unverified assets are rejected before queueing.
- Valid mappings are stored as a per-job immutable sidecar at `asset-scenes/{job_id}.json`; they are not injected into the strict Production JSON schema.
- The worker resolves the project asset root under `CINEMATIC_WORKSPACE/projects/{project_id}` and passes the sidecar into `ProductionOrchestrator`.
- `ProductionOrchestrator` forwards `project_root` and `asset_scenes` into `render_approved_production()`, records the mapping SHA-256 and count in durable job state, and refuses resume if the mapping changed.
- Queued cancellation removes the sidecar. Existing jobs without sidecars continue to render as before.
- The renderer still enforces exact shot frame range, FPS, resolution, verified asset hashes/licences, PNG signature and complete frame coverage; it saves native `.blend` files and includes asset provenance in the render report.

### Automated coverage added

- Browser submission persists the mapping only after project/shot/asset validation.
- Browser submission rejects a mapping for a non-Blender or unknown shot.
- Legacy raw Production JSON submission remains compatible.
- Orchestrator forwards mapping/project-root arguments and pins mapping identity across retry/resume.

**Operational boundary:** project assets must already be installed and verified under `CINEMATIC_WORKSPACE/projects/{project_id}`. This integration does not download assets, bypass owner approval, enable hosted identity, or deploy the application. Blender execution remains local/private and requires the configured Blender Worker.

---

## 2026-12-27 — Asset Scene Workspace Validation Hardening

**Status: implementation on `main`; final CI for the latest hardening commit is running.**

Follow-up work strengthened the browser-to-Blender asset scene path beyond the initial G0 #627 green baseline.

- The project asset endpoint now exposes only installed assets that have an accepted licence status and at least one Blender-importable file (`blend`, `glb`, `gltf`, `fbx`, or `obj`). It includes the verified project-manifest binding hash and supported file metadata.
- The asset composer and browser asset endpoint both verify that the project asset manifest belongs to the requested Production project; copied or mismatched project manifests are rejected.
- Workspace-generated frame ranges are clipped to the approved Production timeline, matching the renderer's exact shot-frame validation.
- Submission limits are now independent: Production JSON up to 2 MiB, scene mappings up to 1 MiB, and an envelope transport ceiling with bounded JSON overhead. Legacy raw Production JSON submission remains supported.
- Additional automated coverage exercises the real asset catalogue install and manifest binding during browser submission, worker loading of the persisted sidecar and project root, project-manifest ownership rejection, and independent request-size boundaries.

### Verification checkpoint

- G0 #627 on `af89ef7`: all four jobs SUCCESS.
- Blender Native Integration Smoke #99 on `9cb1e0c`: both jobs SUCCESS.
- G0 #635 on `7d46ea3`: `production-contract`, `windows-contract`, and `svg-ffmpeg-smoke` SUCCESS; browser container build was still running at the time of this checkpoint.
- G0 #638 on the latest implementation commit `f53a771`: verification running; do not mark the hardening checkpoint fully green until all jobs complete.

**Remaining acceptance gate:** run a real local browser-to-Blender render using an owner-installed starter asset in the actual project workspace, then inspect the resulting MP4 and saved `.blend` provenance. CI smoke tests do not substitute for that operator-level visual acceptance. No deployment or external model inference was enabled.


## 2026-12-27 — Local Asset Scene Acceptance Runbook

- Added `docs/acceptance/LOCAL_ASSET_SCENE_ACCEPTANCE_WINDOWS.md` for the owner-operated Windows acceptance path: browser workspace → authenticated API → durable queue → worker → ProductionOrchestrator → AssetSceneComposer → Blender → MP4 and editable `.blend`.
- The runbook documents loopback-only API/worker startup, shared workspace/environment requirements, renderer capability checks, browser mapping/submission, evidence capture, and failure handling.
- CI verification at the preceding implementation head: G0 #639 SUCCESS (4/4 jobs) and Blender Native Smoke #101 SUCCESS (2/2 jobs). These validate hosted contracts and native Blender smoke, not the physical Windows workstation.
- Acceptance remains OPEN until the operator completes a browser-submitted asset-driven render on the target workstation, inspects the resulting MP4 with ffprobe, reopens the saved `.blend`, verifies asset provenance, and records human visual review.
- No deployment, release, or external Nemotron inference was performed or authorized.


## 2026-12-27 — Asset-Mapped Production E2E Smoke

- Extended `tests/feasibility/blender_native_smoke.py` with a second end-to-end production render using an explicit `asset_scenes` mapping and the already installed, checksum-verified smoke project assets.
- The new path exercises approved Production JSON → mapped Blender shot → `AssetSceneComposer` asset import → Blender frames and editable `.blend` → SVG composite → FFmpeg MP4.
- The smoke asserts that the production report selects the `asset-scene-composer` backend, records both expected installed asset IDs, validates MP4 dimensions/frame rate/frame count, and reopens the saved `.blend` to inspect project/scene/asset provenance and imported object identities.
- CI for implementation commit `859abb2706924e8a7949224bc13f3317de8cfe5b`: G0 #641 and Blender Native Smoke #103 were triggered and were still running at the time of this documentation update. Results must be read from the workflow runs before claiming success.
- This closes a hosted integration-test gap; physical Windows browser acceptance and human visual review remain separate owner gates.


## 2026-12-27 — Asset-Mapped Smoke Test Corrections and CI

- G0 #643 on commit `67ba9e26faf3a315a6a9b274e3371c5c208962d4` completed SUCCESS (4/4 jobs): production contract, Windows contract, SVG/FFmpeg smoke, and browser container build.
- The immediately preceding G0 #642 exposed a test-fixture defect: its synthetic PNG bytes were escaped as literal backslash characters, so the production runner correctly rejected them. Corrected the fixture to write the real PNG signature; G0 #643 confirms the production and Windows contract suites pass.
- Blender Native Smoke #641 exercised the new asset-driven Production path and caught an incorrect expected scene provenance ID in the test assertion. The scene mapping correctly retains `blender-native-smoke`; the smoke assertion has been corrected in commit `e851effc8e712908db5bb225a16933729221ac88`.
- CI for the corrected assertion: G0 #644 and Blender Native Smoke #644 were triggered and were still running when this entry was written. Do not treat the Blender asset-driven smoke as passed until its run reports SUCCESS.
- This is hosted Blender 5.x integration evidence; owner workstation browser acceptance, Blender 5.2.5 local validation, and human visual review remain open.

## 2026-12-27 — Asset-Mapped Blender Native Smoke Verified

**Hosted CI status: PASS. Target Windows workstation acceptance remains OPEN.**

- G0 #647 on documentation head `fee2ed0ab19db6930f20e08718ee1ce16ceac582`: SUCCESS, 4/4 jobs (production contract, Windows contract, SVG/FFmpeg smoke, browser container build). [G0 #647](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51994907303)
- Blender Native Integration Smoke #107 on the same head: SUCCESS, 2/2 jobs. [Blender Native #107](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51994907249)
- Linux native job completed real asset import, `BLENDER_EEVEE_NEXT` rendering, Production JSON → MP4, editable `.blend` save/reopen, asset-driven Production JSON → MP4, and asset-driven `.blend` reopen/provenance assertions. The report records `asset_import=PASS`, `asset_driven_production_json_to_mp4=PASS`, `asset_driven_blend_reopen=PASS`, valid MP4 technical validation, and both expected asset IDs (`smoke-environment`, `starter-rigged-humanoid`).
- The Linux smoke artifact is available at [artifact 17930381755](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51994907249/artifacts/17930381755).
- Windows hosted smoke #107 completed native project save/reopen and uploaded [artifact 17929194002](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/51994907249/artifacts/17929194002). Its log explicitly reports rendering was not run because the headless Windows runner has no supported render device; local EEVEE acceptance is still required.

**Gate disposition:** hosted asset-driven render and saved-`.blend` reopen/provenance gates PASS. The physical Windows browser-workspace → authenticated API → durable worker → Blender → verified MP4 path is NOT YET VERIFIED. Run `docs/acceptance/LOCAL_ASSET_SCENE_ACCEPTANCE_WINDOWS.md` on the target workstation, then record MP4/ffprobe evidence, reopened `.blend` provenance, workstation Blender version/GPU details, and human visual review. No deployment, release, or hosted Nemotron inference was performed or authorized.


## Marathon 2 — Worker Runtime Foundation — 2026-12-27

**Status: IMPLEMENTATION BASELINE ADDED; cloud adapter and deployment gates remain OPEN.**

- Added strict worker runtime manifest parser, JSON Schema, and seven fail-closed regression tests.
- Worker image identity requires immutable OCI SHA-256 digest, explicit Linux platform, Python/Blender/FFmpeg version labels, SBOM digest, headless/non-root execution, restrictive egress policy, and bounded CPU/memory/disk/time limits.
- GPU capability requires an explicit accelerator label and cannot be inferred from CPU CI or an image manifest alone.
- G0 Linux and Windows lanes now run the worker-manifest regression tests.
- M1 remains CI-verified on G0 #662 and Blender Native #117.

**M2 boundary:** this is the portable worker-runtime foundation, not a managed queue/storage implementation. PostgreSQL/object-storage adapters, signed URL broker, identity/tenant enforcement, container scheduling, image signing/scanning, and cloud staging remain blocked on owner approval of provider/region, cost ceiling, identity and retention. Existing SQLite queue remains single-host only. No deployment, paid resources, provider credentials, or production changes were performed.
