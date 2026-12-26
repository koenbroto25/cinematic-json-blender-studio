from __future__ import annotations

import sqlite3
import time
import uuid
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
                    updated_at REAL NOT NULL,
                    worker_id TEXT,
                    heartbeat_at REAL,
                    cancel_requested INTEGER NOT NULL DEFAULT 0,
                    owner_id TEXT NOT NULL DEFAULT 'bootstrap-admin',
                    project_id TEXT NOT NULL DEFAULT 'default'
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
            columns = {row["name"] for row in db.execute("PRAGMA table_info(render_jobs)").fetchall()}
            if "worker_id" not in columns:
                db.execute("ALTER TABLE render_jobs ADD COLUMN worker_id TEXT")
            if "heartbeat_at" not in columns:
                db.execute("ALTER TABLE render_jobs ADD COLUMN heartbeat_at REAL")
            if "cancel_requested" not in columns:
                db.execute("ALTER TABLE render_jobs ADD COLUMN cancel_requested INTEGER NOT NULL DEFAULT 0")
            if "owner_id" not in columns:
                db.execute("ALTER TABLE render_jobs ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'bootstrap-admin'")
            if "project_id" not in columns:
                db.execute("ALTER TABLE render_jobs ADD COLUMN project_id TEXT NOT NULL DEFAULT 'default'")
            db.execute("CREATE INDEX IF NOT EXISTS idx_render_jobs_status_created ON render_jobs(status, created_at)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_render_jobs_heartbeat ON render_jobs(status, heartbeat_at)")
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

    def enqueue(self, job_id: str, manifest_path: Path, output_path: Path, *, owner_id: str = 'bootstrap-admin', project_id: str = 'default', max_pending: int = 8) -> None:
        now = time.time()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            pending = db.execute("SELECT COUNT(*) FROM render_jobs WHERE status IN ('QUEUED','RUNNING')").fetchone()[0]
            if pending >= max_pending:
                db.rollback()
                raise OverflowError("Render queue is full")
            db.execute(
                "INSERT INTO render_jobs(job_id,manifest_path,output_path,status,created_at,updated_at,owner_id,project_id) VALUES(?,?,?,'QUEUED',?,?,?,?)",
                (job_id, str(manifest_path), str(output_path), now, now, owner_id, project_id),
            )
            db.commit()

    def claim_next(self, worker_id: str | None = None) -> dict[str, Any] | None:
        worker_id = worker_id or f"worker-{uuid.uuid4().hex}"
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM render_jobs WHERE status='QUEUED' ORDER BY created_at, job_id LIMIT 1").fetchone()
            if row is None:
                db.commit()
                return None
            now = time.time()
            db.execute("UPDATE render_jobs SET status='RUNNING', attempts=attempts+1, updated_at=?, worker_id=?, heartbeat_at=? WHERE job_id=? AND status='QUEUED'", (now, worker_id, now, row["job_id"]))
            claimed = db.execute("SELECT * FROM render_jobs WHERE job_id=?", (row["job_id"],)).fetchone()
            db.commit()
            return dict(claimed)

    def heartbeat(self, job_id: str, worker_id: str) -> bool:
        now = time.time()
        with self._connect() as db:
            cursor = db.execute(
                "UPDATE render_jobs SET heartbeat_at=?, updated_at=? WHERE job_id=? AND status='RUNNING' AND worker_id=?",
                (now, now, job_id, worker_id),
            )
            return cursor.rowcount == 1

    def cancel_requested(self, job_id: str, worker_id: str) -> bool:
        """Return the durable cancellation request only for the current lease owner."""
        with self._connect() as db:
            row = db.execute(
                "SELECT cancel_requested FROM render_jobs WHERE job_id=? AND status='RUNNING' AND worker_id=?",
                (job_id, worker_id),
            ).fetchone()
            return bool(row["cancel_requested"]) if row else False

    def request_cancel(self, job_id: str) -> str | None:
        """Atomically cancel queued work or persist a cooperative RUNNING cancellation request."""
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
            elif status == "RUNNING":
                db.execute("UPDATE render_jobs SET cancel_requested=1, updated_at=? WHERE job_id=? AND status='RUNNING'", (time.time(), job_id))
                status = "CANCEL_REQUESTED"
            db.commit()
            return status

    def recover_running(self) -> int:
        """Recover only abandoned leases; a live worker keeps its lease fresh."""
        now = time.time()
        stale_before = now - 120
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.execute(
                "UPDATE render_jobs SET status='QUEUED', worker_id=NULL, heartbeat_at=NULL, updated_at=? "
                "WHERE status='RUNNING' AND (heartbeat_at IS NULL OR heartbeat_at < ?)",
                (now, stale_before),
            )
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

    def finish(self, job_id: str, *, succeeded: bool, cancelled: bool = False, error: str | None = None, worker_id: str | None = None) -> None:
        terminal_status = "CANCELLED" if cancelled else ("SUCCEEDED" if succeeded else "FAILED")
        with self._connect() as db:
            if worker_id is None:
                db.execute(
                    "UPDATE render_jobs SET status=?, error=?, updated_at=?, worker_id=NULL, heartbeat_at=NULL WHERE job_id=? AND status='RUNNING'",
                    (terminal_status, error[:2000] if error else None, time.time(), job_id),
                )
            else:
                db.execute(
                    "UPDATE render_jobs SET status=?, error=?, updated_at=?, worker_id=NULL, heartbeat_at=NULL WHERE job_id=? AND status='RUNNING' AND worker_id=?",
                    (terminal_status, error[:2000] if error else None, time.time(), job_id, worker_id),
                )

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM render_jobs WHERE job_id=?", (job_id,)).fetchone()
            return dict(row) if row else None

    def list_recent(self, *, limit: int = 20, owner_id: str | None = None, project_id: str | None = None, admin: bool = False) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 100))
        with self._connect() as db:
            clauses: list[str] = []
            params: list[Any] = []
            if not admin:
                clauses.append("owner_id=?")
                params.append(owner_id or "")
            if project_id:
                clauses.append("project_id=?")
                params.append(project_id)
            where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
            params.append(safe_limit)
            rows = db.execute(
                "SELECT job_id,status,attempts,created_at,updated_at,cancel_requested,owner_id,project_id FROM render_jobs" + where + " ORDER BY created_at DESC, job_id DESC LIMIT ?",
                params,
            ).fetchall()
            return [dict(row) for row in rows]
