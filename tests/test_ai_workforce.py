from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cinematic_studio.ai.prompts import PromptComposer, ResponseImporter
from cinematic_studio.ai.workflow import AgentRunStore, WorkflowError

ROOT = Path(__file__).resolve().parents[1]
TASK_SCHEMA = ROOT / "schemas" / "tasks" / "brief-analysis.schema.json"


class PromptAndImporterTests(unittest.TestCase):
    def setUp(self):
        self.composer = PromptComposer(TASK_SCHEMA)

    def test_prompt_hash_covers_context_and_schema(self):
        first = self.composer.compose_packet(approved_context={"brief": "A"})
        second = self.composer.compose_packet(approved_context={"brief": "B"})
        self.assertNotEqual(first["prompt_template_hash"], second["prompt_template_hash"])
        self.assertEqual("USER_RUNS_KILOCODE_IN_VSCODE", first["model_invocation"])

    def test_prompt_explicitly_routes_through_kilocode(self):
        packet = self.composer.compose_packet()
        text = self.composer.to_text(packet)
        self.assertIn("Kilo Code in VS Code", text)
        self.assertIn("Do not execute code", text)

    def test_prompt_composer_exposes_layered_style_and_format_prompt(self):
        packet = self.composer.compose_layered_packet(
            production_type="cinematic_3d",
            style_id="cinematic_learning_world_3d",
            format_id="landscape_1080p_24",
            task_contract={"id": "VISUAL_TREATMENT", "version": "1.0.0"},
            approved_context={"brief": "Use supplied source only"},
        )
        rendered = self.composer.to_layered_text(packet)
        self.assertIn("universal_constitution", rendered)
        self.assertIn("cinematic_learning_world_3d", rendered)
        self.assertIn("1920", rendered)
        self.assertEqual("USER_RUNS_KILOCODE_IN_VSCODE", packet["model_invocation"])

    def test_valid_response_waits_for_review(self):
        payload = {
            "summary": "Visual production summary",
            "source_supported_points": [{"statement": "A supported point", "source_reference": "source-1"}],
            "visual_opportunities": [{"opportunity": "Use a wide establishing shot", "rationale": "Shows scale"}],
            "uncertainties": [],
            "questions": [],
            "source_references": ["source-1"],
        }
        result = ResponseImporter(task_schema=json.loads(TASK_SCHEMA.read_text())).import_response(json.dumps(payload))
        self.assertTrue(result["valid"])
        self.assertEqual("REVIEW_REQUIRED", result["status"])
        self.assertEqual("REVIEW_REQUIRED", result["approval_status"])

    def test_array_response_rejected(self):
        result = ResponseImporter(task_schema=json.loads(TASK_SCHEMA.read_text())).import_response("[]")
        self.assertFalse(result["valid"])
        self.assertIn("JSON object", result["errors"][0])

    def test_unclosed_fence_rejected(self):
        result = ResponseImporter(task_schema=json.loads(TASK_SCHEMA.read_text())).import_response("```json\n{}")
        self.assertFalse(result["valid"])
        self.assertIn("fence", result["errors"][0])

    def test_truncated_json_rejected(self):
        result = ResponseImporter(task_schema=json.loads(TASK_SCHEMA.read_text())).import_response('{"summary":')
        self.assertFalse(result["valid"])
        self.assertIn("Truncated", result["errors"][0])

    def test_trailing_prose_rejected(self):
        result = ResponseImporter(task_schema=json.loads(TASK_SCHEMA.read_text())).import_response('{"summary":"x"} extra')
        self.assertFalse(result["valid"])
        self.assertIn("Unexpected text", result["errors"][0])

    def test_invalid_task_shape_rejected(self):
        result = ResponseImporter(task_schema=json.loads(TASK_SCHEMA.read_text())).import_response('{"summary":"x"}')
        self.assertFalse(result["valid"])


class AgentRunStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        (Path(self.temp.name) / "project.json").write_text("{}", encoding="utf-8")
        self.store = AgentRunStore(Path(self.temp.name))
        self.packet = {"prompt_template_hash": "a" * 64, "correlation_id": "run-a"}

    def tearDown(self):
        self.temp.cleanup()

    def test_valid_response_requires_human_approval(self):
        run = self.store.create_run("BRIEF_ANALYSIS", self.packet)
        imported = self.store.import_response(run["run_id"], '{"ok":true}', {"valid": True, "data": {"ok": True}, "errors": []})
        self.assertEqual("REVIEW_REQUIRED", imported["status"])
        approved = self.store.decide(run["run_id"], "APPROVE", "Reviewed")
        self.assertEqual("APPROVED", approved["status"])

    def test_invalid_response_cannot_be_approved(self):
        run = self.store.create_run("BRIEF_ANALYSIS", self.packet)
        self.store.import_response(run["run_id"], "bad", {"valid": False, "data": None, "errors": ["invalid"]})
        with self.assertRaises(WorkflowError):
            self.store.decide(run["run_id"], "APPROVE")

    def test_history_survives_new_store_instance(self):
        run = self.store.create_run("BRIEF_ANALYSIS", self.packet)
        other = AgentRunStore(Path(self.temp.name))
        self.assertEqual(run["run_id"], other.get(run["run_id"])["run_id"])


    def test_revision_creates_immutable_child_and_preserves_parent(self):
        parent = self.store.create_run("BRIEF_ANALYSIS", self.packet)
        original_raw = '{"summary":"first"}'
        self.store.import_response(parent["run_id"], original_raw, {
            "valid": True, "data": {"summary": "first"}, "errors": []
        })
        self.store.decide(parent["run_id"], "REQUEST_REVISION", "Add missing visual context")
        parent_before = self.store.get(parent["run_id"]).copy()
        revision_packet = {
            "task_id": "BRIEF_ANALYSIS",
            "prompt_template_hash": "b" * 64,
            "correlation_id": "run-b",
        }
        child = self.store.create_revision_run(
            parent["run_id"], revision_packet, "Add missing visual context"
        )
        self.assertEqual(parent["run_id"], child["parent_run_id"])
        self.assertEqual(1, child["revision_number"])
        self.assertEqual(parent_before["raw_response_sha256"], child["parent_response_sha256"])
        self.assertEqual(parent_before, self.store.get(parent["run_id"]))
        self.assertEqual("READY", child["status"])
        self.assertEqual("Add missing visual context", child["revision_note"])
        with self.assertRaises(WorkflowError):
            self.store.import_response(parent["run_id"], '{"summary":"overwrite"}', {
                "valid": True, "data": {"summary": "overwrite"}, "errors": []
            })

    def test_revision_chain_is_immutable_and_stales_descendants(self):
        parent = self.store.create_run("BRIEF_ANALYSIS", self.packet)
        self.store.import_response(parent["run_id"], '{"v":1}', {
            "valid": True, "data": {"v": 1}, "errors": []
        })
        self.store.decide(parent["run_id"], "REQUEST_REVISION", "first revision")
        child = self.store.create_revision_run(parent["run_id"], {
            "task_id": "BRIEF_ANALYSIS", "prompt_template_hash": "b" * 64,
            "correlation_id": "run-b",
        }, "first revision")
        self.store.import_response(child["run_id"], '{"v":2}', {
            "valid": True, "data": {"v": 2}, "errors": []
        })
        self.store.decide(child["run_id"], "REQUEST_REVISION", "second revision")
        child_before = self.store.get(child["run_id"]).copy()
        grandchild = self.store.create_revision_run(child["run_id"], {
            "task_id": "BRIEF_ANALYSIS", "prompt_template_hash": "c" * 64,
            "correlation_id": "run-c",
        }, "second revision")
        self.assertEqual(2, grandchild["revision_number"])
        self.assertEqual(child_before, self.store.get(child["run_id"]))
        stale = self.store.mark_dependents_stale(parent["run_id"])
        self.assertEqual({"run-b", "run-c"}, set(stale))
        self.assertEqual("STALE", self.store.get(grandchild["run_id"])["status"])

    def test_revision_requires_human_request_and_note(self):
        parent = self.store.create_run("BRIEF_ANALYSIS", self.packet)
        with self.assertRaises(WorkflowError):
            self.store.create_revision_run(parent["run_id"], {
                "task_id": "BRIEF_ANALYSIS", "prompt_template_hash": "b" * 64,
                "correlation_id": "run-b",
            }, "Please revise")
        self.store.import_response(parent["run_id"], '{"ok":true}', {
            "valid": True, "data": {"ok": True}, "errors": []
        })
        self.store.decide(parent["run_id"], "REQUEST_REVISION", "Fix")
        with self.assertRaises(WorkflowError):
            self.store.create_revision_run(parent["run_id"], {
                "task_id": "BRIEF_ANALYSIS", "prompt_template_hash": "b" * 64,
                "correlation_id": "run-b",
            }, " ")

    def test_response_cannot_be_reimported_after_first_import(self):
        run = self.store.create_run("BRIEF_ANALYSIS", self.packet)
        self.store.import_response(run["run_id"], '{"ok":true}', {
            "valid": True, "data": {"ok": True}, "errors": []
        })
        with self.assertRaises(WorkflowError):
            self.store.import_response(run["run_id"], '{"ok":false}', {
                "valid": True, "data": {"ok": False}, "errors": []
            })

    def test_upstream_change_marks_dependents_stale(self):
        upstream = self.store.create_run("UPSTREAM", {**self.packet, "correlation_id": "up"})
        downstream = self.store.create_run("DOWNSTREAM", {**self.packet, "correlation_id": "down"}, [upstream["run_id"]])
        stale = self.store.mark_dependents_stale(upstream["run_id"])
        self.assertEqual([downstream["run_id"]], stale)
        self.assertEqual("STALE", self.store.get(downstream["run_id"])["status"])


if __name__ == "__main__":
    unittest.main()
