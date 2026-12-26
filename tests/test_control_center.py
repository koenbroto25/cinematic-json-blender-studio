from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cinematic_studio.ui.control_center import ControlCenterError, ControlCenterService
from cinematic_studio.ai.tool_gateway import ToolGateway


class ControlCenterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "project.json").write_text(json.dumps({"project_id": "project-1"}), encoding="utf-8")
        self.owner_grants = {}
        self.service = ControlCenterService(self.root, approval_verifier=self._verify_owner_grant)
    def tearDown(self):
        self.temp.cleanup()

    def _issue_owner_grant(self, action, resource):
        grant = {"action": action, "resource": resource, "owner_approved": True,
                 "grant_id": f"test-owner-{len(self.owner_grants) + 1}",
                 "approved_by": "test-owner", "approved_at": "2026-12-26T10:00:00Z"}
        self.owner_grants[grant["grant_id"]] = dict(grant)
        return grant

    def _verify_owner_grant(self, grant):
        expected = self.owner_grants.pop(grant.get("grant_id"), None)
        return expected == grant

    def test_snapshot_reports_registry_and_real_project_state(self):
        snapshot = self.service.snapshot()
        self.assertEqual("project-1", snapshot["project_id"])
        self.assertIn("python_engineer", [agent["agent_id"] for agent in snapshot["agents"]])
        self.assertEqual([], snapshot["missions"])
        self.assertTrue(snapshot["human_approval_required"])

    def test_create_mission_uses_contract_validated_service(self):
        dag = {"mission_id": "cc-mission", "concurrency_limit": 1, "fail_fast": True,
               "tasks": [{"task_id": "task-1", "depends_on": []}]}
        envelope = {
            "task_id": "task-1", "mission_id": "cc-mission", "task_type": "python_implementation",
            "assigned_agent_id": "python_engineer", "title": "Control center test",
            "objective": "Validate service wiring.", "depends_on": [],
            "output_contract": {"schema_id": "proposal.v1", "version": "1.0.0"},
            "acceptance_criteria": ["Mission persisted."], "priority": "normal", "status": "queued",
            "write_scope": ["tests"], "resource_budget": {"max_agent_turns": 2, "max_input_tokens": 1000,
            "max_output_tokens": 500, "max_tool_calls": 2, "timeout_seconds": 30},
            "created_at": "2026-12-25T12:00:00Z", "correlation_id": "cc-run-1",
        }
        result = self.service.create_mission(dag, [envelope])
        self.assertEqual("cc-mission", result["mission_id"])
        self.assertEqual("cc-mission", self.service.snapshot()["missions"][0]["mission_id"])

    def test_dispatch_does_not_claim_success_without_provider_config(self):
        with self.assertRaises(ControlCenterError):
            self.service.dispatch_ready("not-a-mission")



    def test_nemotron_probe_uses_synthetic_context_policy_and_no_live_network(self):
        class FakeProvider:
            def __init__(self, config):
                self.config = config
                self_test = config.allow_external_context
                if self_test:
                    raise AssertionError("project context must remain disabled during provider probe")
            def probe_capabilities(self):
                return {"provider_id": "nvidia_nim", "model_id": self.config.model_id,
                        "available": True, "structured_output": True,
                        "tool_calling": True, "vision": False}

        with patch.dict("os.environ", {
            "NVIDIA_NIM_ENDPOINT": "https://nim.example.com/v1",
            "NVIDIA_NIM_MODEL_ID": "nvidia/test-nemotron",
            "NVIDIA_NIM_API_KEY": "test-secret-not-returned",
        }), patch("cinematic_studio.ui.control_center.NemotronProvider", FakeProvider):
            result = self.service.probe_nemotron()
        self.assertTrue(result["available"])
        self.assertNotIn("test-secret-not-returned", json.dumps(result))

    def test_owner_confirmed_patch_apply_and_rollback(self):
        target = self.root / "tests"
        target.mkdir()
        file_path = target / "sample.txt"
        file_path.write_text("original\n", encoding="utf-8")
        gateway = ToolGateway(self.root)
        proposal = {
            "request_id": "cc-patch-1", "correlation_id": "mission-1", "agent_id": "python_engineer",
            "operation": "patch.propose",
            "workspace_scope": {"workspace_id": "workspace-1", "relative_paths": ["tests/sample.txt"],
                                "authorized_paths": ["tests"]},
            "arguments": {"path": "tests/sample.txt",
                          "patch_text": "--- a/tests/sample.txt\n+++ b/tests/sample.txt\n@@ -1 +1 @@\n-original\n+updated\n"},
            "requested_at": "2026-12-25T12:00:00Z",
            "authorization": {"principal_type": "agent", "owner_approved": False,
                              "grant_id": None, "approved_by": None, "approved_at": None},
        }
        gateway.execute(proposal)
        apply_grant = self._issue_owner_grant("patch.apply", "cc-patch-1")
        applied = self.service.apply_patch("cc-patch-1", approval=apply_grant)
        self.assertEqual("applied", applied["status"])
        self.assertEqual("updated\n", file_path.read_text())
        rollback_grant = self._issue_owner_grant("patch.rollback", "cc-patch-1")
        rolled_back = self.service.rollback_patch("cc-patch-1", approval=rollback_grant)
        self.assertEqual("reverted", rolled_back["status"])
        self.assertEqual("original\n", file_path.read_text())



    def test_patch_apply_requires_desktop_issued_scoped_one_use_grant(self):
        with self.assertRaises(ControlCenterError):
            self.service.apply_patch("missing", approval={
                "action": "patch.apply", "resource": "missing", "owner_approved": True,
                "grant_id": "forged", "approved_by": "attacker", "approved_at": "2026-12-26T10:00:00Z"
            })
        grant = self._issue_owner_grant("patch.apply", "another-patch")
        with self.assertRaises(ControlCenterError):
            self.service.apply_patch("missing", approval=grant)
        with self.assertRaises(ControlCenterError):
            self.service.apply_patch("missing", approval=grant)

    def test_asset_staging_requires_host_issued_approval(self):
        source = self.root / "asset.zip"
        source.write_bytes(b"not a valid archive")
        with self.assertRaises(ControlCenterError):
            self.service.stage_asset("asset-1", "1.0.0", source,
                                     approval={"owner_approved": True, "grant_id": "forged"})

    def test_register_local_asset_metadata_uses_safe_catalog_validation(self):
        metadata = {
            "asset_id": "local-environment-1", "version": "1.0.0", "category": "environment",
            "title": "Local Environment", "source_url": "https://example.invalid/local",
            "license": {"status": "unknown", "identifier": None, "url": None,
                        "evidence_ref": None, "attribution_text": None},
            "files": [{"filename": "environment.glb", "format": "glb", "size_bytes": 1,
                       "sha256": "0" * 64}],
            "blender_compatibility": {"minimum_version": "4.2", "maximum_version": None, "tested_versions": []},
            "dependencies": [], "tags": ["environment"], "installed_status": "catalogued",
        }
        path = self.root / "asset-metadata.json"
        path.write_text(json.dumps(metadata), encoding="utf-8")
        result = self.service.register_asset_metadata(path)
        self.assertEqual("local-environment-1", result["asset_id"])
        self.assertEqual("unknown", result["license"]["status"])

    def test_patch_proposal_reader_rejects_path_escape(self):
        with self.assertRaises(ControlCenterError):
            self.service.read_patch_proposal("../../project.json")
