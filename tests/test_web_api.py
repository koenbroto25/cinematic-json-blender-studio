from __future__ import annotations

import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from fastapi.testclient import TestClient

from web_api.app import create_app


class WebApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app(workspace=Path(self.temp.name), api_token="test-token-that-is-at-least-32-characters")
        self.client = TestClient(self.app)
        self.headers = {"Authorization": "Bearer test-token-that-is-at-least-32-characters"}

    def tearDown(self):
        self.temp.cleanup()

    def test_health_is_public(self):
        response = self.client.get("/health")
        self.assertEqual(200, response.status_code)
        self.assertEqual("ok", response.json()["status"])

    def test_private_routes_require_bearer_token(self):
        response = self.client.get("/api/capabilities")
        self.assertEqual(401, response.status_code)

    def test_invalid_manifest_is_rejected_before_queueing(self):
        response = self.client.post("/api/jobs", headers=self.headers, json={"not": "a production"})
        self.assertEqual(422, response.status_code)
        self.assertFalse((Path(self.temp.name) / "incoming").exists())

    def test_unapproved_manifest_is_rejected(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        manifest["approval"]["facts_approved"] = False
        response = self.client.post("/api/jobs", headers=self.headers, json=manifest)
        self.assertEqual(409, response.status_code)

    def test_approved_manifest_is_accepted_and_persisted_before_dispatch(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        with patch("web_api.app.compile_production"):
            response = self.client.post("/api/jobs", headers=self.headers, json=manifest)
        self.assertEqual(202, response.status_code)
        job_id = response.json()["job_id"]
        saved = Path(self.temp.name) / "incoming" / f"{job_id}.json"
        self.assertTrue(saved.is_file())
        self.assertEqual(manifest, json.loads(saved.read_text(encoding="utf-8")))
        status = self.client.get(f"/api/jobs/{job_id}", headers=self.headers)
        self.assertEqual("QUEUED", status.json()["status"])
        self.assertEqual("QUEUED", self.app.state.job_store.get(job_id)["status"])

    def test_workspace_write_failure_fails_closed_without_queue_record(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        with patch("web_api.app.compile_production"), patch.object(Path, "write_text", side_effect=OSError("disk full")):
            response = self.client.post("/api/jobs", headers=self.headers, json=manifest)
        self.assertEqual(503, response.status_code)
        self.assertEqual([], self.app.state.job_store.list_recent())

    def test_manifest_body_limit_is_enforced(self):
        response = self.client.post("/api/jobs", headers=self.headers, content=b" " * (2 * 1024 * 1024 + 1))
        self.assertEqual(413, response.status_code)

    def test_job_list_requires_authentication(self):
        response = self.client.get("/api/jobs")
        self.assertEqual(401, response.status_code)

    def test_queued_job_can_be_cancelled(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        with patch("web_api.app.compile_production"):
            response = self.client.post("/api/jobs", headers=self.headers, json=manifest)
        job_id = response.json()["job_id"]
        cancelled = self.client.post(f"/api/jobs/{job_id}/cancel", headers=self.headers)
        self.assertEqual(200, cancelled.status_code)
        self.assertEqual("CANCELLED", cancelled.json()["status"])
        self.assertFalse((Path(self.temp.name) / "incoming" / f"{job_id}.json").exists())

    def test_running_job_accepts_cooperative_cancel_request(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        with patch("web_api.app.compile_production"):
            response = self.client.post("/api/jobs", headers=self.headers, json=manifest)
        job_id = response.json()["job_id"]
        self.app.state.job_store.claim_next()
        cancelled = self.client.post(f"/api/jobs/{job_id}/cancel", headers=self.headers)
        self.assertEqual(200, cancelled.status_code)
        self.assertEqual('CANCEL_REQUESTED', cancelled.json()['status'])
        self.assertTrue(self.app.state.job_store.get(job_id)['cancel_requested'])

    def test_invalid_job_id_is_not_disclosed(self):
        response = self.client.get("/api/jobs/not-a-uuid", headers=self.headers)
        self.assertEqual(404, response.status_code)


if __name__ == "__main__":
    unittest.main()
