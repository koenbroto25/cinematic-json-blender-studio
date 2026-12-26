from __future__ import annotations

import ast
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cinematic_studio.renderers.blender_worker import BlenderError, BlenderJob, BlenderWorker
from cinematic_studio.core.process import ProcessCancelled


PNG = b"\x89PNG\r\n\x1a\n" + b"frame"


class BlenderWorkerOutputTests(unittest.TestCase):
    def worker(self, retries=1):
        instance = BlenderWorker("blender", max_retries=retries)
        instance._verified = True
        return instance

    def test_blender_version_probe_has_a_bounded_timeout(self):
        instance = BlenderWorker("blender")
        with patch("cinematic_studio.renderers.blender_worker.run_bounded",
                   side_effect=__import__("subprocess").TimeoutExpired(["blender", "--version"], 30)) as run:
            with self.assertRaisesRegex(BlenderError, "30-second limit"):
                instance.detect()
        self.assertEqual(30, run.call_args.kwargs["timeout"])

    def test_blender_python_api_probe_has_a_bounded_timeout(self):
        instance = self.worker()
        with patch("cinematic_studio.renderers.blender_worker.run_bounded",
                   side_effect=__import__("subprocess").TimeoutExpired(["blender"], 60)) as run:
            with self.assertRaisesRegex(BlenderError, "60-second limit"):
                instance.verify_bpy()
        self.assertEqual(60, run.call_args.kwargs["timeout"])

    def test_job_path_and_engine_substitutions_are_valid_python_literals(self):
        hostile_path = 'C:/Studio/output"; __import__("os").system("not-run") #'
        job = BlenderJob(engine='BLENDER_EEVEE"; print("not-run") #')
        script = BlenderWorker._inject_job_values(
            "OUTPUT = __OUTPUT_DIR__\nENGINE = __ENGINE__\nSTART = __FRAME_START__",
            job, hostile_path,
        )
        parsed = ast.parse(script)
        self.assertEqual(hostile_path, ast.literal_eval(parsed.body[0].value))
        self.assertEqual(job.engine, ast.literal_eval(parsed.body[1].value))
        self.assertEqual(job.frame_start, ast.literal_eval(parsed.body[2].value))

    def test_rejects_nonempty_output_directory_to_prevent_stale_frames(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td)
            (output / "frame_0000.png").write_bytes(PNG)
            with self.assertRaisesRegex(BlenderError, "must be empty"):
                self.worker().render(
                    BlenderJob(frame_start=0, frame_end=0), "print('trusted')", output
                )

    def test_verifies_exact_frame_count_and_png_signatures(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td)

            def fake_run(command, capture_output, text, timeout):
                for n in range(2):
                    (output / f"frame_{n:04d}.png").write_bytes(PNG)

                class Result:
                    returncode = 0
                    stderr = ""
                return Result()

            with patch("cinematic_studio.renderers.blender_worker.run_bounded", side_effect=fake_run):
                result = self.worker(retries=0).render(
                    BlenderJob(frame_start=0, frame_end=1), "print('trusted')", output
                )
            self.assertEqual("success", result["status"])
            self.assertEqual(2, result["frame_count"])

    def test_cooperative_cancellation_is_not_retried(self):
        import threading
        with tempfile.TemporaryDirectory() as td:
            event = threading.Event()
            event.set()
            instance = self.worker(retries=3)
            with patch("cinematic_studio.renderers.blender_worker.run_bounded", side_effect=ProcessCancelled("cancelled")) as run:
                with self.assertRaises(ProcessCancelled):
                    instance.render(BlenderJob(frame_start=0, frame_end=0), "print('trusted')", Path(td), cancel_event=event)
            self.assertEqual(1, run.call_count)

    def test_failed_attempt_partial_frames_are_removed_before_retry(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td)
            calls = {"count": 0}

            def fake_run(command, capture_output, text, timeout):
                calls["count"] += 1
                if calls["count"] == 1:
                    (output / "frame_0000.png").write_bytes(PNG)

                    class Failed:
                        returncode = 1
                        stderr = "transient"
                    return Failed()
                for n in range(2):
                    (output / f"frame_{n:04d}.png").write_bytes(PNG)

                class Success:
                    returncode = 0
                    stderr = ""
                return Success()

            with patch("cinematic_studio.renderers.blender_worker.run_bounded", side_effect=fake_run):
                result = self.worker(retries=1).render(
                    BlenderJob(frame_start=0, frame_end=1), "print('trusted')", output
                )
            self.assertEqual(2, result["frame_count"])
            self.assertEqual(1, result["retries"])
            self.assertEqual(2, calls["count"])


if __name__ == "__main__":
    unittest.main()
