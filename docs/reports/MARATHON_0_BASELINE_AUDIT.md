# Marathon 0 — Baseline Audit & Blocker Map

**Tanggal audit:** 2026-12-27  
**Repository:** koenbroto25/cinematic-json-blender-studio  
**Branch:** `main` only  
**Baseline SHA:** `5498f509358ddf7b5ec9ce7973fb2346f717e0ab`  
**Audit type:** remote repository/code/configuration/CI inventory; no cloud resources provisioned.

## Executive result

**Marathon 0 remote baseline audit: COMPLETE.** Repository inventory, component disposition, current CI evidence, architecture gaps, P0/P1 blockers, and next-step dependencies have been recorded.

**C0 exit status: PARTIAL / OWNER DECISIONS OPEN.** The code audit is complete, but C0's full exit gate still requires an approved cloud provider/region, a cost envelope, staging authorization, retention/backup expectations, and the selected identity/storage/queue services. These decisions must not be guessed or silently provisioned.

The product direction is Cloud-First, Browser-Only UX, Server-Side Rendering. No laptop-side Blender/Python/FFmpeg execution is required for product acceptance.

## 1. Repository and CI baseline

- The repository default branch is `main`; branch enumeration returned only `main` (the follow-up page was empty).
- The recursive Git tree at the baseline contains 253 tracked paths.
- Repository language is Python; project runtime declares Python 3.13+.
- Latest baseline workflows on this exact SHA:
  - [G0 Feasibility Artifacts #651](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/52029242846): **4/4 jobs SUCCESS** — `production-contract`, `windows-contract`, `svg-ffmpeg-smoke`, `browser-container-build`.
  - [Blender Native Integration Smoke #111](https://github.com/koenbroto25/cinematic-json-blender-studio/actions/runs/52029242731): **2/2 jobs SUCCESS** — `blender-windows-smoke`, `blender-native-smoke`.
- Combined result: **6/6 CI jobs SUCCESS** on `5498f509358ddf7b5ec9ce7973fb2346f717e0ab`.
- These runs are code/contract/container-build/hosted-render smoke evidence. They are **not** evidence of a deployed cloud staging service, managed object storage, a distributed queue, multi-user identity, cloud GPU scheduling, or full browser-to-cloud-production acceptance.

## 2. Component inventory and disposition

| Component | Evidence in repository | Classification | Cloud action |
|---|---|---|---|
| Production JSON, schema and semantic validator | `schemas/production.schema.json`, `cinematic_studio/core/schema.py`, compiler and contract tests | REUSE | Preserve canonical contract; version any additive cloud job metadata. |
| Renderer-neutral RenderPlan/compiler | `cinematic_studio/renderers/compiler.py` | REUSE | Keep API validation and worker execution on the same versioned contract. |
| Blender adapter, worker and scene composer | `blender_adapter.py`, `blender_worker.py`, `asset_scene_composer.py` | REUSE + ADAPT | Package as a headless, version-pinned cloud worker; isolate every job and pin assets by checksum. |
| SVG/Inkscape and FFmpeg pipeline | `svg_renderer.py`, `cinematic_studio/ffmpeg/`, production runner | REUSE + ADAPT | Run in the worker image; validate codec/runtime versions and upload immutable outputs. |
| Nemotron provider and agent DAG | `ai/nemotron.py`, `ai/orchestrator.py`, ToolGateway/contracts | REUSE + ADAPT | Add cloud secret/workload identity, budget controls, job-scoped context, trace and live provider acceptance. |
| FastAPI browser API | `web_api/app.py`, `web_api/static/index.html` | ADAPT | Separate stateless control plane from worker data plane; implement real user/project ownership and cloud storage. |
| Job lifecycle | `web_api/job_store.py`, `web_api/worker.py` | ADAPT / PARTIAL REPLACEMENT | SQLite WAL is explicitly a single-node pilot queue; move to managed durable queue/database semantics before horizontal scaling. |
| Workspace and media persistence | `CINEMATIC_WORKSPACE`, shared Docker volume, filesystem paths | REPLACE FOR HOSTED SERVICE | Add object-storage adapter for assets, inputs, frames, .blend, MP4, logs and evidence. Keep only bounded ephemeral worker scratch locally. |
| Authentication and authorization | Shared Basic Auth username/password from environment | REPLACE | Implement individual identity/session, project/job authorization, audit trail, MFA/owner policy as appropriate. |
| Asset Catalog | `cinematic_studio/assets/catalog.py`, project-local paths and bundled starter assets | ADAPT | Store catalogue metadata and immutable asset objects centrally; quarantine, scan, hash and enforce licence/access policy. |
| Container packaging | Root `Dockerfile`, `docker-compose.yml` | ADAPT | Split API and render-worker images/roles; pin Blender/FFmpeg/Inkscape/system dependencies and produce reproducible SBOM/image provenance. |
| Browser UX | Static browser pilot | ADAPT / INCOMPLETE | Build full project, upload, asset mapping, approval, agent, progress, preview and delivery workflows. |
| Cloud infrastructure | No IaC/cloud deployment manifest identified in the 253-path tree | MISSING | Add reproducible staging infrastructure only after provider/cost approval. |
| Managed database/object storage/distributed queue | No PostgreSQL/Redis/S3-compatible adapter or equivalent service integration identified in source/dependencies | MISSING | Select and implement explicit provider-neutral interfaces plus chosen adapters. |
| GPU scheduling and cloud observability | No GPU worker scheduler, metrics/tracing/alerting or cost accounting integration identified | MISSING | Add CPU baseline first; GPU profile and observability before production acceptance. |

## 3. Concrete findings

### 3.1 Existing browser pilot is a single-node precursor

- `Dockerfile` starts FastAPI with one Uvicorn worker and installs Blender, Inkscape and FFmpeg from the base distribution without version pinning those OS packages.
- `docker-compose.yml` runs one API service and one render-worker service. Both mount the same named `cinematic-workspace` volume.
- The browser pilot binds port 8080 to `127.0.0.1` in Compose; it is not an externally deployed cloud service.
- `docs/guides/browser-production-pilot.md` explicitly states the design is single-node, one render worker, SQLite-backed, and not a multi-user hosted service. It lists managed PostgreSQL/Redis, object storage, horizontal worker pools, GPU scheduling, billing/quotas and live Nemotron controls as production gaps.

### 3.2 API identity and ownership are not multi-user ready

- `web_api/app.py` authenticates using one shared Basic Auth username/password pair.
- Job listing uses the administrative view; the API does not derive a per-user identity/session and enforce project/job ownership for each request.
- `JobStore` has `owner_id` and `project_id` columns, but enqueue defaults to `bootstrap-admin` and `default`; these are not a substitute for authenticated tenant/user ownership.
- This is acceptable only as a protected private pilot behind HTTPS and additional host access controls, not as the target browser service.

### 3.3 Queue and worker are tied to shared local storage

- `JobStore` uses SQLite WAL, local workspace paths and atomic claims. Its guide limits operation to one node and one worker replica.
- `web_api/worker.py` claims jobs and invokes the existing `ProductionOrchestrator`; the worker and API rely on the shared workspace volume for manifests, state and outputs.
- This cannot be horizontally scaled safely by simply increasing API/worker replicas or moving the API to ephemeral serverless functions.
- Required cloud transition: durable managed queue/DB, leases/heartbeats, idempotency, explicit retry/dead-letter policy, cancellation, per-job isolated workspace and object-store I/O.

### 3.4 Renderer foundation is reusable, runtime packaging needs hardening

- The canonical Production JSON compiler, Blender worker/scene composer, SVG renderer and FFmpeg pipeline exist.
- The root Docker image installs Blender/Inkscape/FFmpeg from OS repositories without explicit version locks; exact runtime reproducibility and codec/licence compatibility must be established.
- Cloud worker acceptance must prove native Blender execution, .blend save/reopen, real frames, FFmpeg MP4 generation, ffprobe validation and object-store round-trip on the same staging candidate SHA.

### 3.5 Nemotron is implemented as a provider foundation, not live-accepted

- `NemotronProvider`, agent contracts, DAG orchestration, ToolGateway and tests exist.
- Mocked provider/contract tests do not prove the selected NVIDIA NIM endpoint/model is reachable or authorized.
- The live probe and an approved bounded task remain gated on the owner's credential, selected model availability, usage ceiling and explicit permission to send selected context to the hosted provider.

### 3.6 Operational foundations are missing

No deployable cloud infrastructure definition, managed database adapter, object-storage adapter, distributed queue adapter, worker autoscaling/GPU scheduler, centralized metrics/tracing/alerting, cost/usage accounting or documented backup/restore drill was identified in the audited repository tree.

## 4. Prioritized blocker map

### P0 — Must close before first real online vertical slice

| ID | Blocker | Why it blocks | Required outcome |
|---|---|---|---|
| P0-01 | Cloud provider, region and cost envelope not selected | Cannot provision responsibly or size Blender worker resources | Provider comparison, budget ceiling, staging authorization and stop/spend controls approved. |
| P0-02 | Cloud persistence contract absent | Local paths/shared volume are embedded in API and worker flow | Provider-neutral object-storage interface and metadata/state persistence contract; selected adapters. |
| P0-03 | Single-node SQLite queue | No supported distributed lease/worker scaling semantics | Durable managed queue or database-backed job service with idempotency, leases, retry, cancellation and recovery. |
| P0-04 | Shared Basic Auth / no per-user ownership | Project/job isolation and auditability are insufficient | Identity/session and authorization model; enforce ownership at every project/job/artifact endpoint. |
| P0-05 | Worker isolation and reproducibility | A multi-user service must not share writable job state or trust mutable runtime | Version-pinned worker image, non-root execution, per-job workspace, resource/time limits, egress policy and artifact verification. |
| P0-06 | No cloud staging deployment path | No place to run true end-to-end acceptance | Reproducible isolated staging environment, health/readiness, secrets, logs and controlled deployment. |
| P0-07 | No browser-to-object-store production path | User cannot complete the cloud lifecycle | Authenticated project/source upload, asset resolution, enqueue, render, output upload and browser playback/download. |

### P1 — Required before product acceptance / trusted-team operation

| ID | Blocker | Required outcome |
|---|---|---|
| P1-01 | Cloud Asset Studio migration | Versioned catalogue, object storage, quarantine, checksum, licence and immutable asset pinning. |
| P1-02 | Live Nemotron integration | Protected cloud secret, model capability probe, budgets, trace, approval-gated tool actions and live evidence. |
| P1-03 | Browser product workflow incomplete | Project lifecycle, storyboard/shot review, asset mapping, approvals, agent activity, render logs/progress and delivery UX. |
| P1-04 | Observability and cost controls absent | Structured logs, metrics, traces, alerts, queue/render/resource/cost dashboards and operator runbooks. |
| P1-05 | Reliability and recovery not proven in cloud | Worker kill/restart, lease expiry, retry, duplicate prevention, storage/database outage and backup/restore drills. |
| P1-06 | Cloud security acceptance absent | Threat model, upload/asset inspection, identity/authorization tests, secret handling, network egress and OS/container isolation review. |
| P1-07 | CPU/GPU capacity profiles unverified | CPU baseline benchmark, optional GPU compatibility/quota/cost evidence; no GPU claim without a real GPU worker. |

## 5. Dependency graph for next marathon

1. **W0 contract sprint:** freeze API, project/identity, job envelope/state machine, object storage, worker image, RenderPlan and security boundaries.
2. **Owner decision gate:** approve provider/region, spend ceiling, staging authorization, retention and identity approach. No paid provisioning before this gate.
3. **Parallel foundations:** W1 control plane, W2 queue/worker, W3 object storage/assets, W6 Nemotron contracts, W7 browser contract/UI, W8 threat model and test plan.
4. **First vertical slice:** browser login → project → approved fixture upload → job enqueue → cloud Blender worker → FFmpeg → object storage → browser playback/download.
5. **Convergence:** integrate Asset Studio, multi-shot composition, agents, progress, retry/recovery, observability and security.
6. **Online acceptance:** execute on isolated staging; retain exact SHA, worker image digest, logs, output checksums, .blend reopen report, MP4/ffprobe report and independent review.

## 6. Owner decisions required (not inferred)

- Preferred cloud provider/region or permission to compare and recommend.
- Maximum monthly staging spend and per-job/render ceiling.
- Whether staging provisioning and paid service activation are authorized.
- Private owner-only access or named trusted-team accounts; no public SaaS tenancy is assumed.
- Retention/backup expectations for source assets, project files, .blend, MP4 and logs.
- Authorization to use the owner's NVIDIA NIM credentials for a live staging probe.

Until these decisions are recorded, continue repository-only engineering and CI. Do not provision paid cloud resources, add production secrets, deploy to production, change production data, or publish a public service.

## 7. Marathon 0 completion checklist

- [x] Verified current main SHA and branch inventory.
- [x] Enumerated repository tree and implementation entry points.
- [x] Inspected API, authentication, queue, worker, Docker, asset catalog, renderer and Nemotron foundations.
- [x] Inspected browser pilot constraints and current architecture/QA documentation.
- [x] Verified CI workflow outcomes on the baseline SHA (6/6 jobs).
- [x] Classified reusable, adaptable, replaceable and missing components.
- [x] Produced prioritized P0/P1 blocker map and dependency order.
- [x] Recorded owner decisions and explicit no-provisioning boundary.
- [ ] C0 full exit approval: provider/cost/staging/retention/identity decisions remain open.

**Conclusion:** Marathon 0 repository audit is complete. C0 is not declared fully closed because its final architecture/provider and budget approval gates are owner decisions. The next engineering work is the cloud contract sprint, not another local workstation acceptance cycle.
