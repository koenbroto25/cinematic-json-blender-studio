from __future__ import annotations

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from web_api.job_store import JobStore


class JobStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = JobStore(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def enqueue(self, job_id="job-1"):
        self.store.enqueue(job_id, self.root / f"{job_id}.json", self.root / f"{job_id}.mp4")

    def test_queue_is_persistent_across_store_instances(self):
        self.enqueue()
        reopened = JobStore(self.root)
        self.assertEqual("QUEUED", reopened.get("job-1")["status"])

    def test_claim_is_atomic_and_increments_attempt(self):
        self.enqueue()
        claimed = self.store.claim_next()
        self.assertEqual("RUNNING", claimed["status"])
        self.assertEqual(1, claimed["attempts"])
        self.assertIsNone(self.store.claim_next())

    def test_worker_restart_recovers_running_job_with_expired_lease(self):
        import sqlite3

        self.enqueue()
        self.store.claim_next()
        # A fresh heartbeat belongs to a live worker and must not be reclaimed.
        self.assertEqual(0, self.store.recover_running())
        # Model a process that died without being able to refresh its lease.
        with sqlite3.connect(self.store.db_path) as db:
            db.execute(
                "UPDATE render_jobs SET heartbeat_at=? WHERE job_id=?",
                (0, "job-1"),
            )
        self.assertEqual(1, self.store.recover_running())
        self.assertEqual("QUEUED", self.store.get("job-1")["status"])

    def test_completion_is_terminal_and_persisted(self):
        self.enqueue()
        self.store.claim_next()
        self.store.finish("job-1", succeeded=False, error="test failure")
        row = JobStore(self.root).get("job-1")
        self.assertEqual("FAILED", row["status"])
        self.assertEqual("test failure", row["error"])

    def test_concurrent_claims_never_claim_same_job_twice(self):
        self.enqueue("job-a")
        self.enqueue("job-b")
        with ThreadPoolExecutor(max_workers=2) as pool:
            claims = list(pool.map(lambda _index: self.store.claim_next(), range(2)))
        self.assertEqual({"job-a", "job-b"}, {item["job_id"] for item in claims})
        self.assertEqual(2, len({item["job_id"] for item in claims}))

    def test_queued_job_can_be_cancelled_atomically(self):
        self.enqueue()
        self.assertEqual("CANCELLED", self.store.cancel_queued("job-1"))
        self.assertEqual("CANCELLED", self.store.get("job-1")["status"])
        self.assertIsNone(self.store.claim_next())

    def test_running_job_cancel_request_is_durable_and_owner_scoped(self):
        self.enqueue()
        self.store.claim_next(worker_id="worker-a")
        self.assertEqual("CANCEL_REQUESTED", self.store.request_cancel("job-1"))
        self.assertTrue(self.store.cancel_requested("job-1", "worker-a"))
        self.assertFalse(self.store.cancel_requested("job-1", "worker-b"))
        self.assertEqual("RUNNING", self.store.get("job-1")["status"])
        self.store.finish("job-1", succeeded=False, cancelled=True, error="cancelled", worker_id="worker-a")
        self.assertEqual("CANCELLED", self.store.get("job-1")["status"])

    def test_running_job_cannot_be_cancelled_as_queued(self):
        self.enqueue()
        self.store.claim_next()
        self.assertEqual("RUNNING", self.store.cancel_queued("job-1"))

    def test_legacy_queue_schema_migrates_for_cancellation(self):
        import sqlite3
        legacy_root = self.root / "legacy"
        db_path = legacy_root / "control" / "jobs.sqlite3"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(db_path)
        try:
            db.execute("""
                CREATE TABLE render_jobs (
                    job_id TEXT PRIMARY KEY, manifest_path TEXT NOT NULL, output_path TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('QUEUED','RUNNING','SUCCEEDED','FAILED')),
                    attempts INTEGER NOT NULL DEFAULT 0, error TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL
                )
            """)
            db.execute("INSERT INTO render_jobs VALUES('legacy', 'in.json', 'out.mp4', 'QUEUED', 0, NULL, 1, 1)")
            db.commit()
        finally:
            db.close()
        migrated = JobStore(legacy_root)
        row = migrated.get("legacy")
        self.assertEqual("bootstrap-admin", row["owner_id"])
        self.assertEqual("default", row["project_id"])
        self.assertEqual("CANCELLED", migrated.cancel_queued("legacy"))

    def test_recent_jobs_can_be_filtered_by_owner_and_project(self):
        self.store.enqueue("job-a", self.root / "a.json", self.root / "a.mp4", owner_id="alice", project_id="project-a")
        self.store.enqueue("job-b", self.root / "b.json", self.root / "b.mp4", owner_id="bob", project_id="project-b")
        self.assertEqual(["job-a"], [row["job_id"] for row in self.store.list_recent(owner_id="alice")])
        self.assertEqual(["job-a"], [row["job_id"] for row in self.store.list_recent(owner_id="alice", project_id="project-a")])
        self.assertEqual([], self.store.list_recent(owner_id="alice", project_id="project-b"))
        self.assertEqual(2, len(self.store.list_recent(admin=True)))

    def test_queue_limit_is_enforced(self):
        self.enqueue()
        with self.assertRaises(OverflowError):
            self.store.enqueue("job-2", self.root / "2.json", self.root / "2.mp4", max_pending=1)


if __name__ == "__main__":
    unittest.main()
