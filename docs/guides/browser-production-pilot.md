# Browser Production Pilot

## Scope

The first browser surface is a protected, single-node production pilot. It reuses the canonical Production JSON contract and the existing `ProductionOrchestrator`; it does not introduce a second renderer. The browser submits a human-approved manifest, the API validates schema and semantics, and writes the request into a persistent SQLite queue. A separate worker service claims jobs atomically and invokes the existing ProductionOrchestrator/Blender/SVG/FFmpeg pipeline. Job queue state survives API restarts; the worker reconciles interrupted claims on startup and resumes the existing orchestration attempt under its OS job lock.

## Local run

1. Install Docker Engine and Docker Compose.
2. Generate a random API token of at least 32 characters and export it as `CINEMATIC_API_TOKEN` in the server environment. Never commit it or paste it into GitHub issues.
3. Run `docker compose up --build`.
4. Open `http://localhost:8080`, enter the token in the browser, and submit a Production JSON manifest with `facts_approved=true` and `storyboard_approved=true`.
5. Keep the named Docker volume `cinematic-workspace`; deleting it removes projects and render history.

## Deployment requirements

- Use one API replica and one render worker for this pilot. The SQLite queue is durable and shared through the persistent workspace volume, but is intended for a single-node deployment; it is not a substitute for a managed distributed queue. The current worker claims one job at a time.
- Attach persistent storage to `/var/lib/cinematic-studio`. Ephemeral serverless filesystems are not supported for render jobs.
- Keep the service behind HTTPS and restrict access at the hosting layer. The bearer token is a pilot gate, not multi-user identity, tenant isolation, or a substitute for account authentication.
- Configure secrets in the hosting provider's secret manager. NVIDIA NIM values are optional for rendering; they do not turn on AI agent inference automatically.
- Confirm the installed Blender, Inkscape and FFmpeg versions against the workstation/release requirements before accepting a render. The Docker base distribution's package versions may differ from the desktop target.
- Set CPU, memory, disk, job-duration, upload and concurrency limits at the host. Do not expose this pilot to anonymous public traffic.

## Explicit non-goals / remaining production gates

This pilot does not yet provide multi-user accounts, per-user project ownership, managed PostgreSQL/Redis, object storage, horizontally scaled worker pools, GPU scheduling, resumable browser uploads, billing/quotas, or a live Nemotron control panel. A production multi-tenant release must add those services and a per-job isolation boundary before public onboarding. The API deliberately runs one render at a time and uses a persistent local workspace. Do not scale it horizontally or put it on a serverless function platform.

## Acceptance checklist

- [ ] Docker image builds on the selected host architecture.
- [ ] Runtime reports Blender, Inkscape and FFmpeg available and versions are accepted.
- [ ] Protected browser session can submit a known-good approved manifest.
- [ ] Invalid schema, semantic errors, missing approvals, oversized body and missing token fail closed.
- [ ] A real Blender-backed job reaches `SUCCEEDED` and writes a non-empty MP4.
- [ ] Download endpoint returns the exact verified MP4 and SHA-256 matches the job record.
- [ ] Restart preserves job metadata and output on the persistent volume.
- [ ] Human visual/audio review and owner release approval are recorded separately.


## Queue and worker operations

- The API and `render-worker` share the same persistent `cinematic-workspace` volume. Do not give them separate volumes.
- The API accepts at most eight active queued/running jobs; it returns HTTP 429 when that bound is reached.
- SQLite uses WAL mode, a busy timeout and synchronous commits. Queue claims are serialized with `BEGIN IMMEDIATE`.
- The worker requeues stale RUNNING claims when it starts. If the ProductionOrchestrator has an existing RUNNING state, the worker invokes its supported resume path so an interrupted attempt is marked and a fresh isolated attempt is created.
- Run exactly one worker replica in this SQLite pilot. Multiple workers are not a supported scaling mode until concurrency, lease ownership, shutdown and crash-recovery tests are expanded.
- Queue state is durable, but browser identity and job ownership remain shared-token pilot limitations.


## Job history and cancellation

The browser displays the latest 20 jobs and can cancel a job while it is still QUEUED. Cancellation is atomic in the SQLite queue and removes the pending JSON only after the state changes to CANCELLED. A job already RUNNING cannot be force-stopped through this endpoint; the API returns HTTP 409. Cooperative cancellation, process-tree cleanup and automatic retry policies remain future worker-hardening tasks. The queue accepts up to eight QUEUED/RUNNING jobs, with one worker rendering at a time.
