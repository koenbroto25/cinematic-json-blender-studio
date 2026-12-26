from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cinematic_studio.qa.acceptance import AcceptanceError, ProductAcceptance, REQUIRED_GATES


class ProductAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "project.json").write_text(json.dumps({"project_id": "acceptance-project"}))
        self.acceptance = ProductAcceptance(self.root)
    def tearDown(self):
        self.temp.cleanup()

    def test_report_fails_closed_when_live_and_human_gates_are_missing(self):
        report = self.acceptance.build_report()
        self.assertEqual("BLOCKED", report["status"])
        self.assertFalse(report["final_release_approved"])
        self.assertIn("live_nemotron", report["blocking_gates"])
        self.assertIn("owner_final_acceptance", report["blocking_gates"])
        self.assertEqual(len(REQUIRED_GATES), len(report["blocking_gates"]))

    def test_evidence_is_hash_bound_and_tampering_is_detected(self):
        evidence = self.root / "ci-evidence.txt"
        evidence.write_text("CI PASS", encoding="utf-8")
        self.acceptance.record_evidence("linux_ci", evidence, status="passed")
        report = self.acceptance.build_report()
        self.assertEqual("passed", report["gates"]["linux_ci"]["status"])
        evidence.write_text("changed", encoding="utf-8")
        report = self.acceptance.build_report()
        self.assertEqual("invalid_evidence", report["gates"]["linux_ci"]["status"])
        self.assertIn("linux_ci", report["blocking_gates"])


    def test_live_nemotron_gate_requires_real_capability_probe_shape(self):
        invalid = self.root / "invalid-nim.json"
        invalid.write_text(json.dumps({"status": "ready"}), encoding="utf-8")
        with self.assertRaises(AcceptanceError):
            self.acceptance.record_evidence("live_nemotron", invalid, status="passed")

        valid = {
            "status": "ready", "project_context_uploaded": False,
            "model": {"available": True, "model_id": "nvidia/test-nemotron"},
            "capabilities": {"provider_id": "nvidia_nim", "model_id": "nvidia/test-nemotron",
                             "available": True, "structured_output": True, "tool_calling": True,
                             "vision": False},
        }
        evidence = self.root / "nim-probe.json"
        evidence.write_text(json.dumps(valid), encoding="utf-8")
        self.acceptance.record_evidence("live_nemotron", evidence, status="passed")
        self.assertEqual("passed", self.acceptance.build_report()["gates"]["live_nemotron"]["status"])
        valid["project_context_uploaded"] = True
        evidence.write_text(json.dumps(valid), encoding="utf-8")
        report = self.acceptance.build_report()
        self.assertEqual("invalid_evidence", report["gates"]["live_nemotron"]["status"])

    def test_final_owner_acceptance_requires_reviewer_and_note(self):
        evidence = self.root / "owner.txt"
        evidence.write_text("approved", encoding="utf-8")
        with self.assertRaises(AcceptanceError):
            self.acceptance.record_evidence("owner_final_acceptance", evidence, status="approved")
        record = self.acceptance.record_evidence("owner_final_acceptance", evidence, status="approved",
                                                  reviewer="project-owner", note="I reviewed the final evidence.")
        self.assertEqual("approved", record["status"])

    def test_evidence_outside_project_is_rejected(self):
        outside = Path(self.temp.name).parent / "outside-acceptance-evidence.txt"
        outside.write_text("no", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        with self.assertRaises(AcceptanceError):
            self.acceptance.record_evidence("linux_ci", outside, status="passed")
