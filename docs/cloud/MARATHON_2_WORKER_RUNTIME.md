# Marathon 2 — Worker Runtime Foundation

**Status:** implementation baseline added; provider-backed execution remains gated.  
**Scope:** immutable worker image identity, capability declaration, and fail-closed runtime requirements.  
**No provider account, credentials, infrastructure, deployment, or paid resources are created.

## Deliverables

- `cinematic_studio/cloud/worker_manifest.py`: strict runtime manifest parser.
- `schemas/worker-runtime-manifest.schema.json`: JSON Schema Draft 2020-12.
- `tests/test_worker_runtime_manifest.py`: positive and fail-closed regression coverage.
- Worker capability conversion is bound to the pinned Blender, FFmpeg and Python labels.

## Security and reproducibility rules

1. Worker image references are accompanied by an immutable SHA-256 OCI digest; mutable tags alone are insufficient.
2. Linux platform must be explicit (`linux/amd64` or `linux/arm64`).
3. Cloud workers must be headless and non-root.
4. Network policy is deny-by-default or allowlisted egress; unrestricted internet is rejected.
5. CPU, memory, disk and wall-clock limits are mandatory and bounded.
6. SBOM digest is mandatory so the image's software inventory can be verified independently.
7. GPU capability is never inferred from an image label. The worker must advertise an explicit accelerator label when converting to `WorkerCapabilities`.
8. This manifest describes a built artifact; it does not pull, execute, or deploy that artifact.

## What is not claimed

This sprint does not implement a managed PostgreSQL queue, object storage provider, cloud identity, signed URL broker, container scheduler, or deployed worker pool. The M1 `DurableJobQueue` and `ObjectStorage` protocols remain provider-neutral ports. The existing SQLite queue remains single-host only and is not promoted to a distributed queue.

## Exit gates

- [ ] Provider and region selected with owner approval.
- [ ] Cost ceiling and resource quotas approved.
- [ ] Managed database and object storage adapters selected and implemented.
- [ ] Queue adapter passes atomic claim, idempotency, lease fencing, cancellation, retry and dead-letter conformance tests against the selected database.
- [ ] Object adapter passes checksum, metadata, overwrite protection, download and deletion conformance tests against the selected storage.
- [ ] Worker image built, signed/attested, SBOM generated, digest pinned and scanned.
- [ ] Isolated CPU worker execution tested end-to-end; GPU is a separate acceptance gate.
- [ ] Identity, tenant/project ownership, audit logging, backup/restore and retention verified.
- [ ] Staging deployment and browser-to-object-store-to-worker-to-MP4 acceptance explicitly approved and completed.

M2 is therefore an engineering foundation milestone, not cloud production acceptance.
