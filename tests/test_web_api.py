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

    def test_project_tokens_are_isolated_from_other_users_jobs(self):
        issued = self.client.post("/api/admin/tokens", headers=self.headers, json={"principal_id": "user-a", "role": "user", "label": "test"})
        self.assertEqual(201, issued.status_code)
        user_headers = {"Authorization": "Bearer " + issued.json()["token"]}
        project = self.client.post("/api/projects", headers=user_headers, json={"name": "User A project"})
        self.assertEqual(201, project.status_code)
        project_id = project.json()["project_id"]
        user_project_headers = {**user_headers, "X-Project-ID": project_id}
        second_project = self.client.post("/api/projects", headers=user_headers, json={"name": "User A second project"})
        second_project_id = second_project.json()["project_id"]
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        with patch("web_api.app.compile_production"):
            submitted = self.client.post("/api/jobs", headers=user_project_headers, json=manifest)
        self.assertEqual(202, submitted.status_code)
        job_id = submitted.json()["job_id"]
        self.assertEqual(200, self.client.get(f"/api/jobs/{job_id}", headers=user_project_headers).status_code)
        self.assertEqual(404, self.client.get(f"/api/jobs/{job_id}", headers=user_headers).status_code)
        self.assertEqual(404, self.client.get(f"/api/jobs/{job_id}", headers={**user_headers, "X-Project-ID": second_project_id}).status_code)
        other = self.client.post("/api/admin/tokens", headers=self.headers, json={"principal_id": "user-b", "role": "user", "label": "test"})
        other_headers = {"Authorization": "Bearer " + other.json()["token"]}
        self.assertEqual(404, self.client.get(f"/api/jobs/{job_id}", headers=other_headers).status_code)
        self.assertEqual(404, self.client.post(f"/api/jobs/{job_id}/cancel", headers={**other_headers, "X-Project-ID": project_id}).status_code)
        other_project = self.client.post("/api/projects", headers=other_headers, json={"name": "User B project"})
        other_project_id = other_project.json()["project_id"]
        self.assertEqual([], self.client.get("/api/jobs", headers={**other_headers, "X-Project-ID": other_project_id}).json()["jobs"])
        self.assertEqual(404, self.client.get("/api/jobs", headers=other_headers).status_code)
        self.assertEqual(404, self.client.post("/api/jobs", headers={**other_headers, "X-Project-ID": project_id}, json=manifest).status_code)

    def test_user_cannot_issue_or_revoke_access_tokens(self):
        issued = self.client.post("/api/admin/tokens", headers=self.headers, json={"principal_id": "user-c", "role": "user", "label": "test"})
        user_headers = {"Authorization": "Bearer " + issued.json()["token"]}
        self.assertEqual(403, self.client.post("/api/admin/tokens", headers=user_headers, json={"principal_id": "user-d", "role": "user", "label": "test"}).status_code)
        self.assertEqual(403, self.client.post("/api/admin/tokens/revoke", headers=user_headers, json={"token": "anything"}).status_code)

    def test_revoked_user_token_is_rejected(self):
        issued = self.client.post("/api/admin/tokens", headers=self.headers, json={"principal_id": "user-e", "role": "user", "label": "test"})
        token = issued.json()["token"]
        user_headers = {"Authorization": "Bearer " + token}
        self.assertEqual(200, self.client.get("/api/auth/me", headers=user_headers).status_code)
        revoked = self.client.post("/api/admin/tokens/revoke", headers=self.headers, json={"token": token})
        self.assertTrue(revoked.json()["revoked"])
        self.assertEqual(401, self.client.get("/api/auth/me", headers=user_headers).status_code)

    def test_invalid_job_id_is_not_disclosed(self):
        response = self.client.get("/api/jobs/not-a-uuid", headers=self.headers)
        self.assertEqual(404, response.status_code)


if __name__ == "__main__":
    unittest.main()
