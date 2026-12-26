from __future__ import annotations

import base64
import hashlib
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
from fastapi.testclient import TestClient

from cinematic_studio.assets.catalog import AssetCatalog
from web_api.app import create_app


class WebApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.username = "studio-team"
        self.password = "a-private-team-password-for-tests"
        self.app = create_app(workspace=Path(self.temp.name), username=self.username, password=self.password)
        self.client = TestClient(self.app)
        encoded = base64.b64encode(f"{self.username}:{self.password}".encode()).decode()
        self.headers = {"Authorization": f"Basic {encoded}"}

    def tearDown(self):
        self.temp.cleanup()

    def test_health_is_public(self):
        response = self.client.get("/health")
        self.assertEqual(200, response.status_code)
        self.assertEqual("ok", response.json()["status"])

    def test_private_routes_require_shared_username_and_password(self):
        response = self.client.get("/api/capabilities")
        self.assertEqual(401, response.status_code)
        self.assertIn("Basic", response.headers.get("www-authenticate", ""))
        bad = base64.b64encode(b"wrong:credentials").decode()
        response = self.client.get("/api/capabilities", headers={"Authorization": f"Basic {bad}"})
        self.assertEqual(401, response.status_code)
        self.assertEqual(200, self.client.get("/api/auth/check", headers=self.headers).status_code)

    def test_missing_shared_credentials_fail_closed(self):
        app = create_app(workspace=Path(self.temp.name) / "unconfigured", username="", password="")
        response = TestClient(app).get("/api/capabilities")
        self.assertEqual(503, response.status_code)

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

    def test_shared_team_credentials_see_the_same_job_history(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        with patch("web_api.app.compile_production"):
            submitted = self.client.post("/api/jobs", headers=self.headers, json=manifest)
        self.assertEqual(202, submitted.status_code)
        history = TestClient(self.app).get("/api/jobs", headers=self.headers)
        self.assertEqual(200, history.status_code)
        self.assertEqual([submitted.json()["job_id"]], [job["job_id"] for job in history.json()["jobs"]])

    def test_workspace_write_failure_fails_closed_without_queue_record(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        with patch("web_api.app.compile_production"), patch.object(Path, "write_text", side_effect=OSError("disk full")):
            response = self.client.post("/api/jobs", headers=self.headers, json=manifest)
        self.assertEqual(503, response.status_code)
        self.assertEqual([], self.app.state.job_store.list_recent())

    def test_manifest_body_limit_is_enforced(self):
        response = self.client.post("/api/jobs", headers=self.headers, content=b" " * (3 * 1024 * 1024 + 1))
        self.assertEqual(413, response.status_code)

    def test_envelope_enforces_production_json_limit_independently(self):
        oversized = {"production": {"large_field": "x" * (2 * 1024 * 1024)}, "asset_scenes": {}}
        response = self.client.post("/api/jobs", headers=self.headers, json=oversized)
        self.assertEqual(413, response.status_code)
        self.assertFalse((Path(self.temp.name) / "incoming").exists())

    def test_envelope_enforces_asset_scene_mapping_limit_independently(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        oversized_mapping = {"shot-01": {"payload": "x" * (1024 * 1024)}}
        response = self.client.post(
            "/api/jobs", headers=self.headers,
            json={"production": manifest, "asset_scenes": oversized_mapping},
        )
        self.assertEqual(413, response.status_code)
        self.assertFalse((Path(self.temp.name) / "incoming").exists())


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
        self.assertEqual("CANCEL_REQUESTED", cancelled.json()["status"])
        self.assertTrue(self.app.state.job_store.get(job_id)["cancel_requested"])

    def test_invalid_job_id_is_not_disclosed(self):
        response = self.client.get("/api/jobs/not-a-uuid", headers=self.headers)
        self.assertEqual(404, response.status_code)


    def test_project_asset_endpoint_returns_empty_catalog_for_new_local_project(self):
        response = self.client.get("/api/projects/project-001/assets", headers=self.headers)
        self.assertEqual(200, response.status_code, response.text)
        self.assertEqual({"project_id": "project-001", "assets": []}, response.json())

    def test_project_asset_endpoint_lists_only_installed_importable_assets(self):
        project_id = "project-assets"
        project_root = Path(self.temp.name) / "projects" / project_id
        source = Path(self.temp.name) / "asset-source"
        source.mkdir()
        payload = b"browser asset fixture"
        (source / "environment.glb").write_bytes(payload)
        catalog = AssetCatalog(project_root, project_id)
        catalog.add({
            "asset_id": "environment-01", "version": "1.0.0", "category": "environment",
            "title": "Verified Environment", "source_url": "https://example.invalid/environment",
            "license": {"status": "verified", "identifier": "CC0-1.0",
                        "url": "https://example.invalid/license", "evidence_ref": "license-proof",
                        "attribution_text": None},
            "files": [{"filename": "environment.glb", "format": "glb", "size_bytes": len(payload),
                       "sha256": hashlib.sha256(payload).hexdigest()}],
            "blender_compatibility": {"minimum_version": "4.2", "maximum_version": None,
                                      "tested_versions": []},
            "dependencies": [], "tags": ["environment"], "installed_status": "catalogued",
        })
        catalog.stage_install("environment-01", "1.0.0", source,
                              owner_approved=True, approval_id="stage-grant")
        catalog.install_staged("environment-01", "1.0.0",
                               owner_approved=True, approval_id="install-grant")
        response = self.client.get(f"/api/projects/{project_id}/assets", headers=self.headers)
        self.assertEqual(200, response.status_code, response.text)
        self.assertEqual(1, len(response.json()["assets"]))
        asset = response.json()["assets"][0]
        self.assertEqual("environment-01", asset["asset_id"])
        self.assertEqual("verified", asset["license_status"])
        self.assertEqual("glb", asset["files"][0]["format"])
        self.assertEqual(64, len(asset["sha256"]))

    def test_project_asset_endpoint_rejects_unsafe_project_identifier(self):
        response = self.client.get("/api/projects/../escape/assets", headers=self.headers)
        self.assertIn(response.status_code, {404, 422})


    def test_browser_submission_persists_validated_asset_scene_mapping(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        project_id = "minimal-001"
        project_root = Path(self.temp.name) / "projects" / project_id
        source = Path(self.temp.name) / "asset-source"
        source.mkdir()
        payload = b"generated workspace mapping fixture"
        (source / "environment.glb").write_bytes(payload)
        catalog = AssetCatalog(project_root, project_id)
        catalog.add({
            "asset_id": "environment-01", "version": "1.0.0", "category": "environment",
            "title": "Verified Environment", "source_url": "https://example.invalid/environment",
            "license": {"status": "verified", "identifier": "CC0-1.0",
                        "url": "https://example.invalid/license", "evidence_ref": "license-proof",
                        "attribution_text": None},
            "files": [{"filename": "environment.glb", "format": "glb", "size_bytes": len(payload),
                       "sha256": hashlib.sha256(payload).hexdigest()}],
            "blender_compatibility": {"minimum_version": "4.2", "maximum_version": None,
                                      "tested_versions": []},
            "dependencies": [], "tags": ["environment"], "installed_status": "catalogued",
        })
        catalog.stage_install("environment-01", "1.0.0", source,
                              owner_approved=True, approval_id="stage-grant")
        catalog.install_staged("environment-01", "1.0.0",
                               owner_approved=True, approval_id="install-grant")
        project_manifest = json.loads(catalog.manifest_path.read_text(encoding="utf-8"))
        binding_sha = project_manifest["assets"][0]["sha256"]
        scene = {
            "scene_version": "1.0.0", "scene_id": "shot-01-asset-scene", "project_id": project_id,
            "blender_version": "4.2", "frame_rate": {"numerator": 24, "denominator": 1},
            "frame_range": {"start": 0, "end": 23},
            "asset_bindings": [{"asset_id": "environment-01", "version": "1.0.0",
                                "sha256": binding_sha, "role": "environment"}],
            "objects": [
                {"object_id": "asset-environment-01", "kind": "asset", "asset_id": "environment-01",
                 "transform": {"location": [0, 0, 0], "rotation": [0, 0, 0], "scale": [1, 1, 1]}},
                {"object_id": "camera-main", "kind": "camera",
                 "transform": {"location": [7, -10, 6], "rotation": [0, 0, 0], "scale": [1, 1, 1]}},
            ],
            "animations": [],
            "camera": {"object_id": "camera-main", "movement": "static",
                       "target_object_id": "asset-environment-01"},
            "lights": [{"object_id": "key-light", "light_type": "area", "intensity": 1200}],
            "render_settings": {"engine": "BLENDER_EEVEE_NEXT", "resolution_x": 1920,
                                "resolution_y": 1080, "fps": 24, "samples": 16},
        }
        plan = SimpleNamespace(
            project_id=project_id,
            scenes=[SimpleNamespace(shots=[SimpleNamespace(id="shot-01", backends=("blender", "svg"))])],
        )
        with patch("web_api.app.compile_production", return_value=plan):
            response = self.client.post(
                "/api/jobs", headers=self.headers,
                json={"production": manifest, "asset_scenes": {"shot-01": scene}},
            )
        self.assertEqual(202, response.status_code, response.text)
        job_id = response.json()["job_id"]
        sidecar = Path(self.temp.name) / "asset-scenes" / f"{job_id}.json"
        self.assertTrue(sidecar.is_file())
        self.assertEqual({"shot-01": scene}, json.loads(sidecar.read_text(encoding="utf-8")))

    def test_browser_submission_rejects_mapping_for_unknown_or_non_blender_shot(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        plan = SimpleNamespace(
            project_id="minimal-001",
            scenes=[SimpleNamespace(shots=[SimpleNamespace(id="shot-01", backends=("svg",))])],
        )
        with patch("web_api.app.compile_production", return_value=plan):
            response = self.client.post(
                "/api/jobs", headers=self.headers,
                json={"production": manifest, "asset_scenes": {"shot-01": {"project_id": "minimal-001"}}},
            )
        self.assertEqual(422, response.status_code)
        self.assertEqual([], self.app.state.job_store.list_recent())
        self.assertFalse((Path(self.temp.name) / "asset-scenes").exists())

    def test_legacy_production_json_submission_remains_compatible(self):
        fixture = Path(__file__).parent / "fixtures" / "production-valid-minimal.json"
        manifest = json.loads(fixture.read_text(encoding="utf-8"))
        with patch("web_api.app.compile_production"):
            response = self.client.post("/api/jobs", headers=self.headers, json=manifest)
        self.assertEqual(202, response.status_code)
        self.assertFalse((Path(self.temp.name) / "asset-scenes").exists())


if __name__ == "__main__":
    unittest.main()
