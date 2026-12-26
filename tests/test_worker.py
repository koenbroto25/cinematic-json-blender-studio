from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from web_api.job_store import JobStore
from web_api.worker import execute_job


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = JobStore(self.root)
        self.manifest = self.root / "incoming.json"
        self.manifest.write_text("{}", encoding="utf-8")
        self.output = self.root / "output.mp4"

    def tearDown(self):
        self.temp.cleanup()

    def make_running(self, job_id="11111111-1111-4111-8111-111111111111"):
        self.store.enqueue(job_id, self.manifest, self.output)
        return self.store.claim_next()

    def test_first_attempt_starts_new_orchestration(self):
        job = self.make_running()
        with patch("web_api.worker.ProductionOrchestrator") as orchestrator:
            orchestrator.return_value.inspect.return_value = {"status": "SUCCEEDED"}
            execute_job(self.store, self.root, job)
            self.assertFalse(orchestrator.return_value.run.call_args.kwargs["resume"])
        self.assertEqual("SUCCEEDED", self.store.get(job["job_id"])["status"])

    def test_recovered_attempt_resumes_existing_orchestrator_state(self):
        job = self.make_running()
        state = self.root / "jobs" / job["job_id"] / "job.json"
        state.parent.mkdir(parents=True)
        state.write_text('{"status":"RUNNING"}', encoding="utf-8")
        with patch("web_api.worker.ProductionOrchestrator") as orchestrator:
            orchestrator.return_value.inspect.return_value = {"status": "FAILED", "error": "render failed"}
            execute_job(self.store, self.root, job)
            self.assertTrue(orchestrator.return_value.run.call_args.kwargs["resume"])
        self.assertEqual("FAILED", self.store.get(job["job_id"])["status"])

    def test_worker_exception_is_recorded_without_crashing_loop(self):
        job = self.make_running()
        with patch("web_api.worker.ProductionOrchestrator") as orchestrator:
            orchestrator.return_value.run.side_effect = RuntimeError("renderer unavailable")
            execute_job(self.store, self.root, job)
        self.assertEqual("FAILED", self.store.get(job["job_id"])["status"])


if __name__ == "__main__":
    unittest.main()
