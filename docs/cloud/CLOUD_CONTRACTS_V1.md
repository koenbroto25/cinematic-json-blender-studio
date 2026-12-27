# Cloud Contracts v1 — Marathon 1

**Status:** Contract baseline implemented; provider adapters are not yet implemented.  
**Contract version:** 1.0  
**Product direction:** Cloud-First / Browser-Only UX / Server-Side Rendering.  
**Scope:** Provider-neutral contracts only. No cloud SDK, provider account, credential, deployment or paid resource is introduced here.

## 1. Deliverables

- Python data contracts: cinematic_studio/cloud/contracts.py.
- JSON Schema: schemas/cloud-job-envelope.schema.json (Draft 2020-12).
- Contract regression suite: tests/test_cloud_contracts.py.
- Provider ports: ObjectStorage and DurableJobQueue protocols.
- Worker capability advertisement and explicit CPU/GPU profile distinction.

The current FastAPI/SQLite/shared-volume pilot remains unchanged. These contracts are the boundary for subsequent cloud adapters; they do not make the existing pilot horizontally scalable.

## 2. Job envelope

A job envelope is immutable input for one approved render request. It carries:

- contract_version: exact supported contract version (1.0).
- job_id: canonical lowercase UUID.
- idempotency_key: 16–128 safe characters; queue uniqueness is scoped to owner and key.
- project_id and owner_id: trusted identity/ownership references populated by the authenticated control plane, never accepted as authoritative user claims from arbitrary client JSON.
- created_at: timezone-aware ISO-8601 timestamp.
- production_json: immutable object reference and SHA-256.
- render_plan_sha256: hash of the validated canonical RenderPlan.
- worker_profile: cpu-small, cpu-standard, cpu-memory, or gpu.
- assets: immutable asset ID/version/object hash/licence pins.
- retry_policy: bounded attempts and backoff.
- optional correlation_id for trace linkage.

Canonical example:

    {
      "contract_version": "1.0",
      "job_id": "123e4567-e89b-12d3-a456-426614174000",
      "idempotency_key": "idem-key-0123456789",
      "project_id": "project-01",
      "owner_id": "owner-01",
      "created_at": "2026-12-27T12:00:00Z",
      "production_json": {
        "uri": "object://studio-bucket/projects/project-01/production.json",
        "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "size_bytes": 128,
        "content_type": "application/json"
      },
      "render_plan_sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
      "worker_profile": "cpu-standard",
      "assets": [],
      "retry_policy": {
        "max_attempts": 3,
        "initial_backoff_seconds": 15,
        "max_backoff_seconds": 300
      },
      "correlation_id": null
    }

Unknown fields and unsupported contract versions fail closed. The envelope never contains local filesystem paths, signed download URLs, credentials, arbitrary commands, scripts or model-generated executable content.

## 3. Object references and asset pins

- Provider-neutral references use object://bucket/key; adapters map this logical URI to S3-compatible, GCS, Azure or another approved object store.
- References carry SHA-256, byte size and content type. Storage adapters must verify the digest after upload and download.
- Keys must be normalized relative paths. Credentials, query strings, fragments, ports, traversal segments, encoded traversal and backslashes are rejected.
- Signed URLs are short-lived transport details generated at the edge; they are never persisted in job envelopes, manifests or logs.
- Every render asset is pinned by immutable asset_id, version, object reference/hash and licence metadata. REVIEW_REQUIRED and REJECTED assets fail the dispatch gate.
- Duplicate asset IDs in one job are rejected; a job references one exact version of each asset.

## 4. Job lifecycle and retry semantics

Allowed transitions are enforced by assert_job_transition:

| Current state | Allowed next states |
|---|---|
| SUBMITTED | QUEUED, FAILED |
| QUEUED | LEASED, CANCELLED, FAILED |
| LEASED | RUNNING, QUEUED, CANCEL_REQUESTED, FAILED |
| RUNNING | SUCCEEDED, FAILED, CANCEL_REQUESTED, QUEUED |
| CANCEL_REQUESTED | CANCELLED, FAILED |
| FAILED | QUEUED, DEAD_LETTERED |
| SUCCEEDED | terminal |
| CANCELLED | terminal |
| DEAD_LETTERED | terminal |

SUCCEEDED, CANCELLED and DEAD_LETTERED are terminal. FAILED is retryable until the bounded attempt policy is exhausted. A lease expiry may return a non-terminal in-flight job to QUEUED, but only after the durable queue confirms lease expiry.

Queue implementation requirements:

1. Enforce unique (owner_id, idempotency_key); the same key and same canonical request returns the original job, while a different request digest returns a conflict.
2. Claim work atomically with a lease token, worker identity, attempt number and expiry.
3. Heartbeat and finish are lease-fenced; a stale worker cannot renew or terminalize a job after losing ownership.
4. Cancellation is durable and cooperative for running renders; cancellation does not erase provenance or partial-attempt evidence.
5. Retry only classified transient failures; use bounded exponential backoff and a dead-letter state after attempts are exhausted.
6. Keep job state and event history durable outside ephemeral worker disks.

The local SQLite JobStore is not claimed to implement this distributed contract yet.

## 5. Worker profiles and capabilities

- CPU profiles are the first supported cloud implementation target.
- gpu is a separate requested profile. A worker may advertise it only with an explicit accelerator capability label; CPU CI evidence cannot satisfy GPU acceptance.
- Every worker advertises worker ID, supported profiles, Blender/FFmpeg/Python version labels, maximum concurrency and headless capability.
- Cloud workers must be headless. Runtime image digest, OS libraries, fonts/codecs and resource limits will be recorded in the later worker execution manifest.
- Per-job execution must use isolated scratch/output namespaces, non-root execution, bounded CPU/RAM/disk/time, controlled egress and short-lived scoped storage credentials.

## 6. Port boundaries

ObjectStorage defines put_file, download_file, head and delete. Implementations must preserve object identity, metadata and checksum verification.

DurableJobQueue defines submit, claim, heartbeat, request_cancel and finish. Implementations must enforce idempotency, authorization, lease fencing, legal state transitions and durable event/state persistence.

These are ports, not provider adapters. Provider-specific implementation must be selected after a documented capability/cost review and owner authorization.

## 7. Security and trust boundaries

- The control plane derives owner_id and project authorization from authenticated identity; the browser cannot self-assign another owner.
- Every API read/write/download is authorized against project and job ownership.
- Workers receive scoped, short-lived object access, never broad account credentials.
- Agent output is treated as untrusted data. No shell command, Python snippet or arbitrary Blender script is executed from an envelope or model response.
- Asset ingestion must quarantine uploads, enforce size/type/archive limits, prevent path traversal and symlink escapes, verify hashes and record licence/attribution before assets become selectable.
- Do not log lease tokens, signed URLs, API keys, passwords or private source content.

## 8. Compatibility and versioning

- Contract changes are additive within 1.x only when old consumers can safely ignore the new optional field; current decoders reject unknown fields, so coordinated deployment/version negotiation is required before any additive field is used.
- Breaking changes require a new major contract version and explicit adapter compatibility tests.
- Persisted jobs retain their original contract version and are not silently rewritten by a newer worker.
- The JSON Schema and Python validator must be updated together and tested against the same canonical fixtures.

## 9. Exit criteria for this sprint

- [x] Versioned JobEnvelope and strict decoder.
- [x] ObjectRef, AssetPin, bounded RetryPolicy and worker profile/capability contracts.
- [x] Explicit queue/storage ports.
- [x] Legal job-state transition table and terminal-state rules.
- [x] JSON Schema v1.0.
- [x] Positive, negative, serialization, security-boundary and lifecycle tests.
- [x] Linux and Windows CI include the contract regression suite (workflow result pending on the final commit).
- [ ] Selected provider adapters and cloud staging — deferred to owner-approved C1/C2 implementation, not part of this contract-only sprint.
- [ ] Provider, region, spend ceiling and staging authorization — owner decision gate remains open.

**Conclusion:** Marathon 1 contract baseline is implemented. It freezes the interfaces required for W1 control plane, W2 queue/worker and W3 object storage to proceed without choosing or provisioning a cloud vendor prematurely.
