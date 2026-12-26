from __future__ import annotations

import sqlite3
import time
from contextlib import contextmanager
from collections.abc import Iterator
from pathlib import Path
from typing import Any


class JobStore:
    """Small durable SQLite queue for a single shared API/worker workspace."""

    def __init__(self, workspace: Path):
        self.db_path = Path(workspace) / "control" / "jobs.sqlite3"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='render_jobs'").fetchone()
            if existing and "'CANCELLED'" not in (existing["sql"] or ""):
                db.execute("ALTER TABLE render_jobs RENAME TO render_jobs_legacy")
            db.execute("""
                CREATE TABLE IF NOT EXISTS render_jobs (
                    job_id TEXT PRIMARY KEY,
                    manifest_path TEXT NOT NULL,
                    output_path TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','CANCELLED')),
                    attempts INTEGER NOT NULL DEFAULT 0,
                    error TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            legacy = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='render_jobs_legacy'").fetchone()
            if legacy:
                db.execute("""
                    INSERT INTO render_jobs(job_id,manifest_path,output_path,status,attempts,error,created_at,updated_at)
                    SELECT job_id,manifest_path,output_path,status,attempts,error,created_at,updated_at
                    FROM render_jobs_legacy
                """)
                db.execute("DROP TABLE render_jobs_legacy")
            db.execute("CREATE INDEX IF NOT EXISTS idx_render_jobs_status_created ON render_jobs(status, created_at)")
            db.commit()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.db_path, timeout=10, isolation_level=None)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("PRAGMA synchronous=FULL")
            yield db
        finally:
            db.close()

    def enqueue(self, job_id: str, manifest_path: Path, output_path: Path, *, max_pending: int = 8) -> None:
        now = time.time()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            pending = db.execute("SELECT COUNT(*) FROM render_jobs WHERE status IN ('QUEUED','RUNNING')").fetchone()[0]
            if pending >= max_pending:
                db.rollback()
                raise OverflowError("Render queue is full")
            db.execute(
                "INSERT INTO render_jobs(job_id,manifest_path,output_path,status,created_at,updated_at) VALUES(?,?,?,'QUEUED',?,?)",
                (job_id, str(manifest_path), str(output_path), now, now),
            )
            db.commit()

    def claim_next(self) -> dict[str, Any] | None:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM render_jobs WHERE status='QUEUED' ORDER BY created_at, job_id LIMIT 1").fetchone()
            if row is None:
                db.commit()
                return None
            now = time.time()
            db.execute("UPDATE render_jobs SET status='RUNNING', attempts=attempts+1, updated_at=? WHERE job_id=? AND status='QUEUED'", (now, row["job_id"]))
            claimed = db.execute("SELECT * FROM render_jobs WHERE job_id=?", (row["job_id"],)).fetchone()
            db.commit()
            return dict(claimed)

    def recover_running(self) -> int:
        """Requeue jobs left RUNNING when the single worker process restarts."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.execute("UPDATE render_jobs SET status='QUEUED', updated_at=? WHERE status='RUNNING'", (time.time(),))
            db.commit()
            return cursor.rowcount

    def cancel_queued(self, job_id: str) -> str | None:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status FROM render_jobs WHERE job_id=?", (job_id,)).fetchone()
            if row is None:
                db.rollback()
                return None
            status = row["status"]
            if status == "QUEUED":
                db.execute("UPDATE render_jobs SET status='CANCELLED', updated_at=? WHERE job_id=? AND status='QUEUED'", (time.time(), job_id))
                status = "CANCELLED"
            db.commit()
            return status

    def finish(self, job_id: str, *, succeeded: bool, error: str | None = None) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE render_jobs SET status=?, error=?, updated_at=? WHERE job_id=? AND status='RUNNING'",
                ("SUCCEEDED" if succeeded else "FAILED", error[:2000] if error else None, time.time(), job_id),
            )

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM render_jobs WHERE job_id=?", (job_id,)).fetchone()
            return dict(row) if row else None

    def list_recent(self, *, limit: int = 20) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 100))
        with self._connect() as db:
            rows = db.execute(
                "SELECT job_id,status,attempts,created_at,updated_at FROM render_jobs ORDER BY created_at DESC, job_id DESC LIMIT ?",
                (safe_limit,),
            ).fetchall()
            return [dict(row) for row in rows]
