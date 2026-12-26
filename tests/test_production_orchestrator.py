from __future__ import annotations

import json
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from cinematic_studio.renderers.orchestrator import (
    OrchestrationError, ProductionOrchestrator,
)


class ProductionOrchestratorTests(unittest.TestCase):
    def test_persists_successful_job_and_output_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "production.json"
            source.write_text('{"approval":{"facts_approved":true}}', encoding="utf-8")
            output = root / "out.mp4"

            def fake_render(production, frames_dir, staged_output, **kwargs):
                staged_output.parent.mkdir(parents=True, exist_ok=True)
                staged_output.write_bytes(b"mp4")
                staged_output.with_suffix(".render-manifest.json").write_text(
                    json.dumps({"status": "success"}), encoding="utf-8"
                )
                return {"status": "success", "frame_count": 1}

            with patch("cinematic_studio.renderers.orchestrator.compile_production") as compile_plan, patch(
                "cinematic_studio.renderers.orchestrator.render_approved_production", side_effect=fake_render
            ):
                compile_plan.return_value.scenes = []
                state = ProductionOrchestrator(root / "workspace").run(
                    source, output, job_id=str(uuid.uuid4())
                )
            self.assertEqual("SUCCEEDED", state["status"])
            self.assertEqual(b"mp4", output.read_bytes())
            self.assertEqual("OUTPUT_PROMOTED", state["checkpoint"])
            self.assertTrue(state["output_sha256"])

    def test_failed_job_can_retry_in_a_fresh_attempt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "production.json"
            source.write_text("{}", encoding="utf-8")
            output = root / "out.mp4"
            job_id = str(uuid.uuid4())
            calls = {"count": 0}

            def fake_render(*args, **kwargs):
                calls["count"] += 1
                if calls["count"] == 1:
                    raise RuntimeError("simulated renderer failure")
                args[2].write_bytes(b"recovered")
                return {"status": "success"}

            with patch("cinematic_studio.renderers.orchestrator.compile_production") as compile_plan, patch(
                "cinematic_studio.renderers.orchestrator.render_approved_production", side_effect=fake_render
            ):
                compile_plan.return_value.scenes = []
                runner = ProductionOrchestrator(root / "workspace")
                with self.assertRaisesRegex(RuntimeError, "simulated"):
                    runner.run(source, output, job_id=job_id)
                state = runner.run(source, output, job_id=job_id, resume=True)
            self.assertEqual("SUCCEEDED", state["status"])
            self.assertEqual(2, state["attempt"])
            self.assertEqual("FAILED", state["attempts"][0]["status"])
            self.assertEqual("SUCCEEDED", state["attempts"][1]["status"])
            self.assertEqual(b"recovered", output.read_bytes())

    def test_resume_rejects_changed_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "production.json"
            source.write_text("{}", encoding="utf-8")
            runner = ProductionOrchestrator(root / "workspace")
            job_id = str(uuid.uuid4())
            with patch("cinematic_studio.renderers.orchestrator.compile_production") as compile_plan, patch(
                "cinematic_studio.renderers.orchestrator.render_approved_production", side_effect=RuntimeError("fail")
            ):
                compile_plan.return_value.scenes = []
                with self.assertRaises(RuntimeError):
                    runner.run(source, root / "out.mp4", job_id=job_id)
                source.write_text('{"changed":true}', encoding="utf-8")
                with self.assertRaisesRegex(OrchestrationError, "Production JSON changed"):
                    runner.run(source, root / "out.mp4", job_id=job_id, resume=True)

    def test_skips_orphaned_attempt_directory_without_reusing_it(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "production.json"
            source.write_text("{}", encoding="utf-8")
            job_id = str(uuid.uuid4())
            job_dir = root / "workspace" / "jobs" / job_id
            (job_dir / "attempt-001").mkdir(parents=True)
            def successful_render(production, frames_dir, staged_output, **kwargs):
                staged_output.write_bytes(b"safe-new-attempt")
                return {"status": "success"}
            with patch("cinematic_studio.renderers.orchestrator.compile_production") as compile_plan, patch(
                "cinematic_studio.renderers.orchestrator.render_approved_production", side_effect=successful_render
            ):
                compile_plan.return_value.scenes = []
                state = ProductionOrchestrator(root / "workspace").run(source, root / "out.mp4", job_id=job_id)
            self.assertEqual(2, state["attempt"])
            self.assertTrue((job_dir / "attempt-001").is_dir())
            self.assertTrue((job_dir / "attempt-002").is_dir())
    def test_job_id_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(OrchestrationError, "canonical UUID"):
                ProductionOrchestrator(Path(temp)).inspect("../escape")

    def test_interrupted_running_job_can_resume_after_process_exit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "production.json"
            source.write_text("{}", encoding="utf-8")
            output = root / "out.mp4"
            job_id = str(uuid.uuid4())
            runner = ProductionOrchestrator(root / "workspace")
            with patch("cinematic_studio.renderers.orchestrator.compile_production") as compile_plan, patch(
                "cinematic_studio.renderers.orchestrator.render_approved_production", side_effect=RuntimeError("terminated")
            ):
                compile_plan.return_value.scenes = []
                with self.assertRaises(RuntimeError):
                    runner.run(source, output, job_id=job_id)
            state_path = root / "workspace" / "jobs" / job_id / "job.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["status"] = "RUNNING"
            state["attempts"][-1]["status"] = "RUNNING"
            state_path.write_text(json.dumps(state), encoding="utf-8")

            def successful_render(production, frames_dir, staged_output, **kwargs):
                staged_output.write_bytes(b"recovered-after-interrupt")
                return {"status": "success"}

            with patch("cinematic_studio.renderers.orchestrator.compile_production") as compile_plan, patch(
                "cinematic_studio.renderers.orchestrator.render_approved_production", side_effect=successful_render
            ):
                compile_plan.return_value.scenes = []
                resumed = runner.run(source, output, job_id=job_id, resume=True)
            self.assertEqual("SUCCEEDED", resumed["status"])
            self.assertEqual("INTERRUPTED", resumed["attempts"][0]["status"])
            self.assertEqual(2, resumed["attempt"])


    def test_asset_scene_mapping_is_forwarded_and_pinned_across_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "production.json"
            source.write_text("{}", encoding="utf-8")
            project_root = root / "projects" / "project-1"
            project_root.mkdir(parents=True)
            mapping = {"shot-01": {"scene_id": "scene-01", "project_id": "project-1"}}
            captured = {}

            def fake_render(production, frames_dir, staged_output, **kwargs):
                captured.update(kwargs)
                staged_output.write_bytes(b"asset-scene-output")
                return {"status": "success", "asset_scene_count": len(kwargs.get("asset_scenes", {}))}

            runner = ProductionOrchestrator(root / "workspace")
            job_id = str(uuid.uuid4())
            with patch("cinematic_studio.renderers.orchestrator.compile_production") as compile_plan, patch(
                "cinematic_studio.renderers.orchestrator.render_approved_production", side_effect=fake_render
            ):
                compile_plan.return_value.scenes = []
                state = runner.run(
                    source, root / "out.mp4", job_id=job_id,
                    project_root=project_root, asset_scenes=mapping,
                )
            self.assertEqual("SUCCEEDED", state["status"])
            self.assertEqual(mapping, captured["asset_scenes"])
            self.assertEqual(project_root.resolve(), captured["project_root"])
            self.assertEqual(1, state["asset_scene_count"])
            self.assertTrue(state["asset_scene_sha256"])

            changed = {"shot-01": {"scene_id": "scene-02", "project_id": "project-1"}}
            with self.assertRaisesRegex(OrchestrationError, "Asset scene mapping changed"):
                runner.run(
                    source, root / "out.mp4", job_id=job_id, resume=True,
                    project_root=project_root, asset_scenes=changed,
                )


if __name__ == "__main__":
    unittest.main()
