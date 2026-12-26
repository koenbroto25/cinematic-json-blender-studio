from __future__ import annotations

import json
import sqlite3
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

    def test_worker_loads_asset_scene_sidecar_and_passes_project_root(self):
        job = self.make_running()
        project_id = "project-asset-01"
        self.manifest.write_text(json.dumps({"project": {"id": project_id}}), encoding="utf-8")
        project_root = self.root / "projects" / project_id
        project_root.mkdir(parents=True)
        mapping = {"shot-01": {"project_id": project_id, "scene_id": "shot-01-asset-scene"}}
        sidecar = self.root / "asset-scenes" / f"{job['job_id']}.json"
        sidecar.parent.mkdir(parents=True)
        sidecar.write_text(json.dumps(mapping), encoding="utf-8")
        with patch("web_api.worker.ProductionOrchestrator") as orchestrator:
            orchestrator.return_value.inspect.return_value = {"status": "SUCCEEDED"}
            execute_job(self.store, self.root, job)
        kwargs = orchestrator.return_value.run.call_args.kwargs
        self.assertEqual(mapping, kwargs["asset_scenes"])
        self.assertEqual(project_root.resolve(), kwargs["project_root"])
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


    def test_heartbeat_keeps_active_worker_lease_from_recovery(self):
        job = self.make_running()
        worker_id = job["worker_id"]
        self.assertTrue(self.store.heartbeat(job["job_id"], worker_id))
        self.assertEqual(0, self.store.recover_running())
        self.assertEqual("RUNNING", self.store.get(job["job_id"])["status"])

    def test_stale_worker_lease_is_recovered(self):
        import sqlite3
        job = self.make_running()
        with sqlite3.connect(self.store.db_path) as db:
            db.execute("UPDATE render_jobs SET heartbeat_at=? WHERE job_id=?", (0, job["job_id"]))
        self.assertEqual(1, self.store.recover_running())
        recovered = self.store.get(job["job_id"])
        self.assertEqual("QUEUED", recovered["status"])
        self.assertIsNone(recovered["worker_id"])


    def test_constructor_failure_stops_heartbeat_and_fails_claim(self):
        job = self.make_running()
        threads = []

        class FakeEvent:
            def wait(self, _seconds):
                return True

            def is_set(self):
                return False

            def set(self):
                pass

        class FakeThread:
            def __init__(self, target, **_kwargs):
                self.target = target
                self.joined = False
                threads.append(self)

            def start(self):
                pass

            def join(self, timeout=None):
                self.joined = True

        with patch("web_api.worker.threading.Event", FakeEvent), \
             patch("web_api.worker.threading.Thread", FakeThread), \
             patch("web_api.worker.ProductionOrchestrator", side_effect=RuntimeError("init failed")):
            execute_job(self.store, self.root, job)

        self.assertTrue(threads[0].joined)
        self.assertEqual("FAILED", self.store.get(job["job_id"])["status"])

    def test_heartbeat_retries_transient_sqlite_lock_error(self):
        job = self.make_running()
        waits = [False, False, False, True]
        heartbeat_calls = []

        class FakeEvent:
            def wait(self, _seconds):
                return waits.pop(0)

            def is_set(self):
                return False

            def set(self):
                pass

        class FakeThread:
            def __init__(self, target, **_kwargs):
                self.target = target

            def start(self):
                self.target()

            def join(self, timeout=None):
                pass

        def heartbeat_with_transient_lock(job_id, worker_id):
            heartbeat_calls.append((job_id, worker_id))
            if len(heartbeat_calls) == 1:
                raise sqlite3.OperationalError("database is locked")
            return True

        with patch("web_api.worker.threading.Event", FakeEvent), \
             patch("web_api.worker.threading.Thread", FakeThread), \
             patch.object(self.store, "heartbeat", side_effect=heartbeat_with_transient_lock), \
             patch("web_api.worker.ProductionOrchestrator") as orchestrator:
            orchestrator.return_value.inspect.return_value = {"status": "SUCCEEDED"}
            execute_job(self.store, self.root, job)

        self.assertEqual(2, len(heartbeat_calls))
        self.assertEqual("SUCCEEDED", self.store.get(job["job_id"])["status"])

    def test_lost_lease_signals_cancellation_and_does_not_finalize(self):
        job = self.make_running()
        threads = []

        class FakeEvent:
            def __init__(self):
                self.was_set = False

            def wait(self, _seconds):
                return False

            def is_set(self):
                return self.was_set

            def set(self):
                self.was_set = True

        class FakeThread:
            def __init__(self, target, **_kwargs):
                self.target = target
                threads.append(self)

            def start(self):
                self.target()

            def join(self, timeout=None):
                pass

        with patch("web_api.worker.threading.Thread", FakeThread), \
             patch.object(self.store, "heartbeat", return_value=False), \
             patch("web_api.worker.ProductionOrchestrator") as orchestrator:
            orchestrator.return_value.inspect.return_value = {"status": "SUCCEEDED"}
            execute_job(self.store, self.root, job)
            event = orchestrator.return_value.run.call_args.kwargs["cancel_event"]
            self.assertTrue(event.is_set())

        current = self.store.get(job["job_id"])
        self.assertEqual("RUNNING", current["status"])
        self.assertEqual(job["worker_id"], current["worker_id"])

    def test_api_cancel_request_stops_render_and_finishes_cancelled(self):
        from cinematic_studio.core.process import ProcessCancelled
        job = self.make_running()
        class FakeEvent:
            def __init__(self):
                self.flag = False
            def wait(self, _seconds):
                return False
            def is_set(self):
                return self.flag
            def set(self):
                self.flag = True
        class FakeThread:
            def __init__(self, target, **_kwargs):
                self.target = target
            def start(self):
                self.target()
            def join(self, timeout=None):
                pass
        with patch("web_api.worker.threading.Event", FakeEvent), \
             patch("web_api.worker.threading.Thread", FakeThread), \
             patch.object(self.store, "heartbeat", return_value=True), \
             patch.object(self.store, "cancel_requested", return_value=True), \
             patch("web_api.worker.ProductionOrchestrator") as orchestrator:
            orchestrator.return_value.run.side_effect = ProcessCancelled("API cancellation")
            execute_job(self.store, self.root, job)
        self.assertEqual("CANCELLED", self.store.get(job["job_id"])["status"])

    def test_worker_cannot_heartbeat_another_workers_job(self):
        job = self.make_running()
        self.assertFalse(self.store.heartbeat(job["job_id"], "different-worker"))


if __name__ == "__main__":
    unittest.main()
