from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from cinematic_studio.cloud.contracts import (
    CONTRACT_VERSION,
    AssetPin,
    CloudContractError,
    JobEnvelope,
    JobState,
    ObjectRef,
    RetryPolicy,
    WorkerCapabilities,
    WorkerProfile,
    assert_job_transition,
)

ROOT = Path(__file__).resolve().parents[1]


def sample_object(uri: str = "object://studio-bucket/projects/p-01/production.json") -> ObjectRef:
    return ObjectRef(uri=uri, sha256="a" * 64, size_bytes=128, content_type="application/json")


def sample_job() -> JobEnvelope:
    asset = AssetPin(
        asset_id="environment-starter",
        version="1.0.0",
        object_ref=sample_object("object://studio-bucket/assets/environment.blend"),
        license_id="CC0-1.0",
    )
    return JobEnvelope(
        job_id="123e4567-e89b-12d3-a456-426614174000",
        idempotency_key="idem-key-0123456789",
        project_id="project-01",
        owner_id="owner-01",
        created_at="2026-12-27T12:00:00Z",
        production_json=sample_object(),
        render_plan_sha256="b" * 64,
        assets=(asset,),
        worker_profile=WorkerProfile.CPU_STANDARD,
    )


class ObjectRefTests(unittest.TestCase):
    def test_round_trip(self):
        item = sample_object()
        self.assertEqual(item, ObjectRef.from_dict(item.to_dict()))

    def test_rejects_local_file_uri(self):
        with self.assertRaisesRegex(CloudContractError, "object://bucket/key"):
            ObjectRef("file:///tmp/production.json", "a" * 64, 1, "application/json")

    def test_rejects_path_traversal(self):
        with self.assertRaisesRegex(CloudContractError, "normalized relative key"):
            sample_object("object://studio-bucket/projects/../secret.json")

    def test_rejects_encoded_path_traversal(self):
        with self.assertRaisesRegex(CloudContractError, "normalized relative key"):
            sample_object("object://studio-bucket/projects/%2e%2e/secret.json")

    def test_rejects_invalid_port(self):
        with self.assertRaisesRegex(CloudContractError, "port is invalid"):
            sample_object("object://studio-bucket:abc/key")

    def test_rejects_query_and_credentials(self):
        with self.assertRaisesRegex(CloudContractError, "credentials"):
            sample_object("object://user:password@studio-bucket/key?token=secret")

    def test_rejects_invalid_digest_and_size(self):
        with self.assertRaises(CloudContractError):
            ObjectRef("object://studio-bucket/key", "A" * 64, 10, "application/json")
        with self.assertRaises(CloudContractError):
            ObjectRef("object://studio-bucket/key", "a" * 64, -1, "application/json")


class AssetPinTests(unittest.TestCase):
    def test_approved_asset_passes_dispatch_gate(self):
        sample_job().validate_for_dispatch()

    def test_unapproved_asset_fails_dispatch_gate(self):
        job = sample_job()
        pending = AssetPin("pending-asset", "1", sample_object(), "license-pending", "REVIEW_REQUIRED")
        job = JobEnvelope(
            job_id=job.job_id, idempotency_key=job.idempotency_key, project_id=job.project_id,
            owner_id=job.owner_id, created_at=job.created_at, production_json=job.production_json,
            render_plan_sha256=job.render_plan_sha256, assets=(pending,),
        )
        with self.assertRaisesRegex(CloudContractError, "not approved"):
            job.validate_for_dispatch()

    def test_duplicate_asset_ids_are_rejected(self):
        job = sample_job()
        duplicate = AssetPin("environment-starter", "2", sample_object(), "CC0-1.0")
        with self.assertRaisesRegex(CloudContractError, "duplicate"):
            JobEnvelope(
                job_id=job.job_id, idempotency_key=job.idempotency_key, project_id=job.project_id,
                owner_id=job.owner_id, created_at=job.created_at, production_json=job.production_json,
                render_plan_sha256=job.render_plan_sha256, assets=(job.assets[0], duplicate),
            )


class JobEnvelopeTests(unittest.TestCase):
    def test_json_schema_accepts_canonical_envelope(self):
        schema = json.loads((ROOT / "schemas/cloud-job-envelope.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(sample_job().to_dict()))
        self.assertEqual([], errors)

    def test_json_schema_rejects_local_path(self):
        schema = json.loads((ROOT / "schemas/cloud-job-envelope.schema.json").read_text(encoding="utf-8"))
        payload = sample_job().to_dict()
        payload["production_json"]["uri"] = "C:/renders/production.json"
        errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(payload))
        self.assertTrue(errors)

    def test_round_trip_is_deterministic_and_versioned(self):
        job = sample_job()
        payload = job.to_dict()
        self.assertEqual(CONTRACT_VERSION, payload["contract_version"])
        self.assertEqual(payload, JobEnvelope.from_dict(payload).to_dict())
        self.assertEqual(payload, JobEnvelope.from_dict(copy.deepcopy(payload)).to_dict())

    def test_rejects_unknown_fields_to_prevent_silent_contract_drift(self):
        payload = sample_job().to_dict()
        payload["shell_command"] = "unsafe"
        with self.assertRaisesRegex(CloudContractError, "unknown fields"):
            JobEnvelope.from_dict(payload)

    def test_rejects_unknown_contract_version(self):
        payload = sample_job().to_dict()
        payload["contract_version"] = "2.0"
        with self.assertRaisesRegex(CloudContractError, "unsupported contract_version"):
            JobEnvelope.from_dict(payload)

    def test_rejects_naive_timestamp(self):
        with self.assertRaisesRegex(CloudContractError, "include a timezone"):
            JobEnvelope(
                job_id="123e4567-e89b-12d3-a456-426614174000", idempotency_key="idem-key-0123456789",
                project_id="project-01", owner_id="owner-01", created_at="2026-12-27T12:00:00",
                production_json=sample_object(), render_plan_sha256="b" * 64,
            )

    def test_rejects_noncanonical_uuid_case(self):
        with self.assertRaisesRegex(CloudContractError, "canonical UUID"):
            JobEnvelope(
                job_id="123E4567-E89B-12D3-A456-426614174000", idempotency_key="idem-key-0123456789",
                project_id="project-01", owner_id="owner-01", created_at="2026-12-27T12:00:00Z",
                production_json=sample_object(), render_plan_sha256="b" * 64,
            )

    def test_rejects_invalid_idempotency_key(self):
        with self.assertRaisesRegex(CloudContractError, "idempotency_key"):
            JobEnvelope(
                job_id="123e4567-e89b-12d3-a456-426614174000", idempotency_key="short",
                project_id="project-01", owner_id="owner-01", created_at="2026-12-27T12:00:00Z",
                production_json=sample_object(), render_plan_sha256="b" * 64,
            )

    def test_rejects_local_path_instead_of_object_reference(self):
        payload = sample_job().to_dict()
        payload["production_json"]["uri"] = "C:/renders/production.json"
        with self.assertRaises(CloudContractError):
            JobEnvelope.from_dict(payload)


class RetryAndWorkerTests(unittest.TestCase):
    def test_retry_policy_bounds(self):
        self.assertEqual(3, RetryPolicy().max_attempts)
        with self.assertRaises(CloudContractError):
            RetryPolicy(max_attempts=11)
        with self.assertRaises(CloudContractError):
            RetryPolicy(initial_backoff_seconds=301, max_backoff_seconds=300)

    def test_worker_capabilities_require_headless_supported_profile(self):
        worker = WorkerCapabilities(
            worker_id="worker-cpu-01", profiles=(WorkerProfile.CPU_STANDARD,),
            blender_version="5.2.5", ffmpeg_version="9.0.1", python_version="3.13.5",
        )
        self.assertTrue(worker.supports(WorkerProfile.CPU_STANDARD))
        self.assertFalse(worker.supports(WorkerProfile.GPU))
        with self.assertRaisesRegex(CloudContractError, "accelerator"):
            WorkerCapabilities(
                worker_id="worker-gpu-01", profiles=(WorkerProfile.GPU,),
                blender_version="5.2.5", ffmpeg_version="9.0.1", python_version="3.13.5",
            )
        with self.assertRaisesRegex(CloudContractError, "headlessly"):
            WorkerCapabilities(
                worker_id="worker-gui-01", profiles=(WorkerProfile.CPU_SMALL,),
                blender_version="5.2.5", ffmpeg_version="9.0.1", python_version="3.13.5", headless=False,
            )


class JobStateMachineTests(unittest.TestCase):
    def test_happy_path(self):
        assert_job_transition(JobState.SUBMITTED, JobState.QUEUED)
        assert_job_transition(JobState.QUEUED, JobState.LEASED)
        assert_job_transition(JobState.LEASED, JobState.RUNNING)
        assert_job_transition(JobState.RUNNING, JobState.SUCCEEDED)

    def test_retry_path_and_dead_letter(self):
        assert_job_transition(JobState.RUNNING, JobState.FAILED)
        assert_job_transition(JobState.FAILED, JobState.QUEUED)
        assert_job_transition(JobState.FAILED, JobState.DEAD_LETTERED)

    def test_cancellation_path(self):
        assert_job_transition(JobState.RUNNING, JobState.CANCEL_REQUESTED)
        assert_job_transition(JobState.CANCEL_REQUESTED, JobState.CANCELLED)

    def test_terminal_states_cannot_be_reopened(self):
        for state in (JobState.SUCCEEDED, JobState.CANCELLED, JobState.DEAD_LETTERED):
            with self.subTest(state=state), self.assertRaises(CloudContractError):
                assert_job_transition(state, JobState.QUEUED)

    def test_invalid_transition_is_rejected(self):
        with self.assertRaisesRegex(CloudContractError, "invalid job state transition"):
            assert_job_transition(JobState.SUBMITTED, JobState.SUCCEEDED)


if __name__ == "__main__":
    unittest.main()
