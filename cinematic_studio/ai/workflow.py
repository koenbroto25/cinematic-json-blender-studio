"""Local-first AI Workforce run history and approval state.

This module never invokes a model. It records user-mediated Kilo Code runs and
requires explicit human approval before downstream work can proceed.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class WorkflowError(Exception):
    pass


class AgentRunStore:
    STATUSES = {
        "PENDING", "READY", "RUNNING", "RESPONSE_IMPORTED", "VALIDATION_FAILED",
        "REVIEW_REQUIRED", "APPROVED", "REVISION_REQUESTED", "REJECTED",
        "STALE", "FAILED", "CANCELLED",
    }

    def __init__(self, project_root: Path):
        self.root = Path(project_root).resolve()
        if not (self.root / "project.json").is_file():
            raise WorkflowError(f"Not a valid Cinematic Studio project: {self.root}")
        self.directory = self.root / "manifests" / "ai_workforce"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "runs.json"

    def _read(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"version": 1, "runs": []}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("runs"), list):
                raise WorkflowError("AI run history has an invalid structure")
            return data
        except (OSError, json.JSONDecodeError) as exc:
            raise WorkflowError(f"Cannot read AI run history: {exc}") from exc

    def _write(self, data: dict[str, Any]) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(prefix=".runs-", suffix=".tmp", dir=self.directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.path)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    @staticmethod
    def _digest(raw: str) -> str:
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def create_run(self, task_id: str, prompt_packet: dict[str, Any],
                   dependencies: list[str] | None = None) -> dict[str, Any]:
        if not isinstance(prompt_packet, dict) or not prompt_packet.get("prompt_template_hash"):
            raise WorkflowError("A versioned prompt packet is required")
        now = datetime.now(timezone.utc).isoformat()
        run = {
            "run_id": prompt_packet.get("correlation_id") or self._digest(now + task_id)[:16],
            "task_id": task_id,
            "status": "READY",
            "prompt_hash": prompt_packet["prompt_template_hash"],
            "prompt_packet": prompt_packet,
            "dependencies": list(dependencies or []),
            "raw_response": None,
            "raw_response_sha256": None,
            "output": None,
            "validation_errors": [],
            "decision": None,
            "created_at": now,
            "updated_at": now,
        }
        data = self._read()
        if any(item.get("run_id") == run["run_id"] for item in data["runs"]):
            raise WorkflowError(f"Run already exists: {run['run_id']}")
        data["runs"].append(run)
        self._write(data)
        return run

    def create_revision_run(self, parent_run_id: str, prompt_packet: dict[str, Any],
                            revision_note: str) -> dict[str, Any]:
        """Create an immutable child run from a human-requested revision.

        The parent response and decision are never overwritten. The new prompt
        must be independently composed and receives its own run/correlation ID.
        """
        if not isinstance(revision_note, str) or not revision_note.strip():
            raise WorkflowError("A non-empty human revision note is required")
        if not isinstance(prompt_packet, dict) or not prompt_packet.get("prompt_template_hash"):
            raise WorkflowError("A newly composed, versioned revision prompt is required")
        data = self._read()
        parent = self._find(data, parent_run_id)
        if parent.get("status") != "REVISION_REQUESTED" or (parent.get("decision") or {}).get("value") != "REQUEST_REVISION":
            raise WorkflowError("Only a run with an explicit REQUEST_REVISION decision can be revised")
        if not parent.get("raw_response_sha256") or not isinstance(parent.get("raw_response"), str):
            raise WorkflowError("Revision parent must retain its original raw response and checksum")
        if parent.get("task_id") != prompt_packet.get("task_id", parent.get("task_id")):
            raise WorkflowError("Revision task must match the parent task")
        child_id = prompt_packet.get("correlation_id")
        if not child_id or child_id == parent_run_id:
            raise WorkflowError("Revision prompt must have a new correlation_id")
        if any(item.get("run_id") == child_id for item in data["runs"]):
            raise WorkflowError(f"Run already exists: {child_id}")
        revision_number = int(parent.get("revision_number", 0)) + 1
        now = datetime.now(timezone.utc).isoformat()
        child = {
            "run_id": child_id,
            "task_id": parent["task_id"],
            "status": "READY",
            "prompt_hash": prompt_packet["prompt_template_hash"],
            "prompt_packet": prompt_packet,
            "dependencies": list(parent.get("dependencies", [])) + [parent_run_id],
            "parent_run_id": parent_run_id,
            "revision_of": parent_run_id,
            "revision_number": revision_number,
            "parent_response_sha256": parent.get("raw_response_sha256"),
            "parent_decision": parent.get("decision"),
            "revision_note": revision_note,
            "raw_response": None,
            "raw_response_sha256": None,
            "output": None,
            "validation_errors": [],
            "decision": None,
            "created_at": now,
            "updated_at": now,
        }
        data["runs"].append(child)
        self._write(data)
        return child

    def import_response(self, run_id: str, raw_response: str,
                        import_result: dict[str, Any]) -> dict[str, Any]:
        data = self._read()
        run = self._find(data, run_id)
        if run.get("status") not in {"READY", "RUNNING"}:
            raise WorkflowError(
                "A response can only be imported once into a READY or RUNNING run; "
                "create a new revision run instead of overwriting history"
            )
        run["raw_response"] = raw_response
        run["raw_response_sha256"] = self._digest(raw_response)
        run["output"] = import_result.get("data")
        run["validation_errors"] = list(import_result.get("errors", []))
        run["status"] = "REVIEW_REQUIRED" if import_result.get("valid") else "VALIDATION_FAILED"
        run["decision"] = None
        run["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._write(data)
        return run

    def decide(self, run_id: str, decision: str, note: str = "") -> dict[str, Any]:
        if decision not in {"APPROVE", "REQUEST_REVISION", "REJECT"}:
            raise WorkflowError("Decision must be APPROVE, REQUEST_REVISION or REJECT")
        data = self._read()
        run = self._find(data, run_id)
        if run["status"] != "REVIEW_REQUIRED":
            raise WorkflowError("Only a valid response awaiting review can receive a decision")
        status = {"APPROVE": "APPROVED", "REQUEST_REVISION": "REVISION_REQUESTED", "REJECT": "REJECTED"}[decision]
        run["status"] = status
        run["decision"] = {"value": decision, "note": note, "at": datetime.now(timezone.utc).isoformat()}
        run["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._write(data)
        return run

    def mark_dependents_stale(self, changed_run_id: str) -> list[str]:
        data = self._read()
        stale_ids = []
        changed = {changed_run_id}
        progress = True
        while progress:
            progress = False
            for run in data["runs"]:
                if run["run_id"] not in changed and any(dep in changed for dep in run.get("dependencies", [])):
                    if run["status"] != "STALE":
                        run["status"] = "STALE"
                        run["decision"] = None
                        run["updated_at"] = datetime.now(timezone.utc).isoformat()
                    changed.add(run["run_id"])
                    stale_ids.append(run["run_id"])
                    progress = True
        self._write(data)
        return stale_ids

    def get(self, run_id: str) -> dict[str, Any]:
        return self._find(self._read(), run_id)

    @staticmethod
    def _find(data: dict[str, Any], run_id: str) -> dict[str, Any]:
        for run in data["runs"]:
            if run.get("run_id") == run_id:
                return run
        raise WorkflowError(f"AI run not found: {run_id}")
