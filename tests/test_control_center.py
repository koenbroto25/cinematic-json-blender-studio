from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cinematic_studio.ui.control_center import ControlCenterError, ControlCenterService


class ControlCenterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "project.json").write_text(json.dumps({"project_id": "project-1"}), encoding="utf-8")
        self.service = ControlCenterService(self.root)
    def tearDown(self):
        self.temp.cleanup()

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

    def test_patch_proposal_reader_rejects_path_escape(self):
        with self.assertRaises(ControlCenterError):
            self.service.read_patch_proposal("../../project.json")
