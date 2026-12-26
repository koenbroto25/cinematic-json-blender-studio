"""Durable agent-run lifecycle and cross-platform workspace write locks.

The lock manager fails closed on collisions. Stale lock files are not deleted
automatically; an operator must inspect and remove a stale lock deliberately.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterator

from cinematic_studio.ai.agent_contracts import AgentContractValidator


class AgentRunStateError(RuntimeError):
    """A run transition or persisted state is invalid."""


class WorkspaceLockConflict(RuntimeError):
    """Another task already holds the requested workspace path."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_relative_path(value: str) -> bool:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        return False
    if value.startswith("/") or any(part in {"", ".", ".."} for part in value.split("/")):
        return False
    return not PurePosixPath(value).is_absolute()


class WorkspaceFileLockManager:
    """Atomic exclusive file locks keyed by normalized project-relative path."""

    def __init__(self, workspace_root: Path):
        self.root = Path(workspace_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock_dir = self.root / ".agent-locks"
        self.lock_dir.mkdir(exist_ok=True)
        try:
            self.lock_dir.resolve().relative_to(self.root)
        except ValueError as exc:
            raise AgentRunStateError("Lock directory resolves outside workspace root") from exc

    @contextmanager
    def hold(self, relative_path: str, *, owner_id: str) -> Iterator[None]:
        if not _safe_relative_path(relative_path):
            raise AgentRunStateError(f"Unsafe workspace path: {relative_path!r}")
        target = (self.root / PurePosixPath(relative_path)).resolve(strict=False)
        try:
            target.relative_to(self.root)
        except ValueError as exc:
            raise AgentRunStateError("Workspace path resolves outside workspace root") from exc
        normalized = PurePosixPath(relative_path).as_posix()
        lock_name = hashlib.sha256(normalized.encode("utf-8")).hexdigest() + ".lock"
        lock_path = self.lock_dir / lock_name
        payload = json.dumps({
            "path": normalized,
            "owner_id": owner_id,
            "created_at": _now(),
        }, ensure_ascii=False).encode("utf-8")
        try:
            descriptor = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise WorkspaceLockConflict(f"Workspace path is locked: {normalized}") from exc
        try:
            os.write(descriptor, payload)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        try:
            yield
        finally:
            try:
                lock_path.unlink()
            except FileNotFoundError:
                pass


class AgentRunStateStore:
    """Atomic durable state store with an explicit, testable transition graph."""

    TRANSITIONS = {
        "queued": {"ready", "blocked", "cancelled"},
        "ready": {"running", "blocked", "cancelled"},
        "running": {"blocked", "waiting_approval", "succeeded", "failed", "cancelled", "stale"},
        "blocked": {"ready", "failed", "cancelled"},
        "waiting_approval": {"ready", "succeeded", "failed", "cancelled"},
        "succeeded": {"stale"},
        "failed": set(),
        "cancelled": set(),
        "stale": set(),
    }

    def __init__(self, workspace_root: Path):
        self.root = Path(workspace_root).resolve()
        self.run_dir = self.root / "agent-runs"
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.locks = WorkspaceFileLockManager(self.root)
        self.contracts = AgentContractValidator()

    def _path(self, run_id: str) -> Path:
        if not isinstance(run_id, str) or not run_id or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._:-" for c in run_id):
            raise AgentRunStateError("Invalid run_id")
        return self.run_dir / f"{run_id}.json"

    def _read(self, path: Path) -> dict[str, Any]:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise AgentRunStateError(f"Cannot read run state: {exc}") from exc
        result = self.contracts.validate("agent_run_state", value)
        if not result["valid"]:
            raise AgentRunStateError("Persisted run state is invalid: " + "; ".join(result["errors"]))
        return value

    def _write(self, path: Path, value: dict[str, Any]) -> None:
        result = self.contracts.validate("agent_run_state", value)
        if not result["valid"]:
            raise AgentRunStateError("Refusing invalid run state: " + "; ".join(result["errors"]))
        fd, temporary = tempfile.mkstemp(prefix=".agent-run-", suffix=".tmp", dir=self.run_dir)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(value, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def create_run(self, run_id: str, mission_id: str, task_id: str, *, approval_required: bool = True) -> dict[str, Any]:
        path = self._path(run_id)
        with self.locks.hold(f"agent-runs/{run_id}.json", owner_id="run-store"):
            if path.exists():
                raise AgentRunStateError(f"Run already exists: {run_id}")
            now = _now()
            run = {
                "run_id": run_id,
                "mission_id": mission_id,
                "task_id": task_id,
                "state": "queued",
                "attempt": 0,
                "created_at": now,
                "updated_at": now,
                "approval_required": bool(approval_required),
                "decision": {
                    "status": "pending" if approval_required else "not_required",
                    "reviewer_id": None,
                    "note": None,
                    "decided_at": None,
                },
                "event_log": [{
                    "event_id": f"{run_id}:created",
                    "event_type": "created",
                    "actor_id": "system",
                    "occurred_at": now,
                    "evidence_ref": None,
                }],
            }
            self._write(path, run)
            return run

    def transition(
        self,
        run_id: str,
        target_state: str,
        *,
        actor_id: str,
        actor_role: str = "agent",
        owner_approved: bool = False,
        note: str | None = None,
    ) -> dict[str, Any]:
        path = self._path(run_id)
        with self.locks.hold(f"agent-runs/{run_id}.json", owner_id=actor_id):
            if not path.is_file():
                raise AgentRunStateError(f"Run not found: {run_id}")
            run = self._read(path)
            current = run["state"]
            if target_state not in self.TRANSITIONS.get(current, set()):
                raise AgentRunStateError(f"Invalid run transition: {current} -> {target_state}")
            if target_state == "succeeded" and run["approval_required"]:
                if current != "waiting_approval" or actor_role != "owner" or not owner_approved:
                    raise AgentRunStateError("Owner approval is required before this run can succeed")
            if current == "waiting_approval" and target_state in {"ready", "failed"} and actor_role != "owner":
                raise AgentRunStateError("Only an owner may decide a run awaiting approval")
            now = _now()
            event_type = {
                "ready": "ready",
                "running": "started",
                "blocked": "blocked",
                "waiting_approval": "review_requested",
                "succeeded": "approved" if current == "waiting_approval" else "output_recorded",
                "failed": "failed",
                "cancelled": "cancelled",
                "stale": "staled",
            }[target_state]
            run["state"] = target_state
            run["updated_at"] = now
            if target_state == "running":
                run["attempt"] += 1
            if target_state in {"succeeded", "ready", "failed"} and current == "waiting_approval":
                decision_status = {"succeeded": "approved", "ready": "changes_requested", "failed": "rejected"}[target_state]
                run["decision"] = {
                    "status": decision_status,
                    "reviewer_id": actor_id,
                    "note": note,
                    "decided_at": now,
                }
            run["event_log"].append({
                "event_id": f"{run_id}:{len(run['event_log']) + 1}",
                "event_type": event_type,
                "actor_id": actor_id,
                "occurred_at": now,
                "evidence_ref": None,
            })
            self._write(path, run)
            return run

    def get(self, run_id: str) -> dict[str, Any]:
        path = self._path(run_id)
        if not path.is_file():
            raise AgentRunStateError(f"Run not found: {run_id}")
        return self._read(path)
