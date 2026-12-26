from __future__ import annotations

import json
import tempfile
import unittest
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
        self.app.state.executor.shutdown(wait=False, cancel_futures=True)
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

    def test_manifest_body_limit_is_enforced(self):
        response = self.client.post("/api/jobs", headers=self.headers, content=b" " * (2 * 1024 * 1024 + 1))
        self.assertEqual(413, response.status_code)

    def test_invalid_job_id_is_not_disclosed(self):
        response = self.client.get("/api/jobs/not-a-uuid", headers=self.headers)
        self.assertEqual(404, response.status_code)


if __name__ == "__main__":
    unittest.main()
