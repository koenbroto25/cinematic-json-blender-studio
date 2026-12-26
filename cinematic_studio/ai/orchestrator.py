"""Bounded DAG orchestration for the Nemotron specialist-agent workforce.

This service plans and records agent work. Model output is always held for
validation and independent human review; it is never applied as code.
"""
from __future__ import annotations

import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cinematic_studio.ai.agent_contracts import AgentContractValidator, AgentContractError
from cinematic_studio.ai.nemotron import NemotronProvider
from cinematic_studio.ai.run_state import AgentRunStateStore


class MissionError(RuntimeError):
    """Mission planning, scheduling or persistence failed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


_AGENT_BRIEFS = {
    "python_engineer": "You are the Python Platform Engineer. Propose bounded Python implementation plans and tests.",
    "blender_engineer": "You are the Blender Python Engineer. Propose safe declarative bpy implementation plans; never emit executable scripts.",
    "asset_lifecycle": "You are the Asset Library and Licensing Agent. Research metadata and licensing; never assume an unverified licence.",
    "test_qa": "You are the independent Test and Render QA Agent. Identify reproducible checks and evidence.",
    "security_reviewer": "You are the independent Security Reviewer. Threat-model the proposed change and identify blockers.",
    "technical_planner": "You are the Technical Planner. Produce scoped tasks, dependencies and measurable acceptance criteria.",
    "scene_composer": "You are the 3D Scene Composer. Propose declarative scene composition using approved asset references.",
    "visual_art_director": "You are the Visual Art Director. Propose visual direction without inventing source facts.",
    "storyboard_editorial": "You are the Storyboard Editor. Propose shot plans and timing grounded in approved source.",
    "narration_editorial": "You are the Narration and Editorial Agent. Preserve approved wording and timing constraints.",
    "documentation_roadmap": "You are the Documentation and Roadmap Agent. Report evidence-backed changes and unresolved gates.",
    "animation_camera_director": "You are the Animation and Camera Director. Propose frame-accurate camera and motion directives.",
    "product_repository_architect": "You are the Product and Repository Architect. Analyze architecture and bounded repository impact.",
    "studio_orchestrator": "You are the Studio Orchestrator. Coordinate task decomposition and report dependencies.",
}


class MissionOrchestrator:
    """Persisted DAG scheduler with bounded concurrent model calls and approvals."""

    def __init__(self, workspace_root: Path, provider: NemotronProvider | None = None,
                 *, contracts: AgentContractValidator | None = None):
        self.root = Path(workspace_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.directory = self.root / "agent-missions"
        self.directory.mkdir(exist_ok=True)
        self.provider = provider
        self.contracts = contracts or AgentContractValidator()
        self.registry = self.contracts.load_agent_registry()
        self.agent_ids = {agent["agent_id"] for agent in self.registry["agents"]}
        self.runs = AgentRunStateStore(self.root)
        self.recover_interrupted_runs()

    def _path(self, mission_id: str) -> Path:
        if not mission_id or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._:-" for ch in mission_id):
            raise MissionError("Invalid mission_id")
        return self.directory / f"{mission_id}.json"

    def _write(self, path: Path, payload: dict[str, Any]) -> None:
        fd, temporary = tempfile.mkstemp(prefix=".mission-", suffix=".tmp", dir=self.directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def _read(self, mission_id: str) -> dict[str, Any]:
        try:
            data = json.loads(self._path(mission_id).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise MissionError("Mission record is unavailable or invalid") from exc
        if not isinstance(data, dict) or data.get("mission_id") != mission_id:
            raise MissionError("Mission record identity mismatch")
        return data

    def recover_interrupted_runs(self) -> list[dict[str, str]]:
        """Requeue safe in-flight tasks after a process restart.

        Provider generation is read-only, so an interrupted request may be
        retried at least once. Retries are bounded to three dispatch attempts;
        dependency-invalid tasks remain blocked and are never resurrected.
        """
        recovered: list[dict[str, str]] = []
        if not self.directory.is_dir():
            return recovered
        for mission_path in sorted(self.directory.glob("*.json")):
            mission_id = mission_path.stem
            record = self._read(mission_id)
            changed = False
            for task_id, task in record["tasks"].items():
                if task.get("state") != "running":
                    continue
                old_run_id = task.get("run_id")
                if old_run_id:
                    try:
                        run = self.runs.get(old_run_id)
                    except Exception:
                        run = None
                    if run and run.get("state") in {"queued", "ready", "running", "waiting_approval"}:
                        target = "failed" if run["state"] == "running" else "cancelled"
                        self.runs.transition(
                            old_run_id, target, actor_id="studio-recovery", actor_role="system",
                            note="Interrupted by process restart; no unreviewed result was restored.",
                        )
                dependencies = task["envelope"].get("depends_on", [])
                invalid_dependency = any(
                    record["tasks"][dependency].get("state") in {"failed", "cancelled", "blocked", "stale"}
                    for dependency in dependencies
                )
                attempts = int(task.get("attempt", 0))
                if invalid_dependency:
                    task["state"] = "blocked"
                    task["review"] = "blocked_by_dependency"
                    event = "task_recovered_blocked"
                elif attempts >= 3:
                    task["state"] = "failed"
                    task["review"] = "blocked"
                    task["error"] = "restart_retry_limit_exceeded"
                    event = "task_recovery_retry_limit"
                else:
                    task["state"] = "queued"
                    task["review"] = "not_started"
                    task["error"] = None
                    event = "task_requeued_after_restart"
                task["run_id"] = None
                task["output"] = None
                task.pop("cancel_requested", None)
                record["events"].append({
                    "event": event, "task_id": task_id, "previous_run_id": old_run_id,
                    "attempt": attempts, "at": _now(),
                })
                recovered.append({"mission_id": mission_id, "task_id": task_id, "event": event})
                changed = True
            if changed:
                record["updated_at"] = _now()
                self._write(mission_path, record)
        return recovered

    def create_mission(self, dag: dict[str, Any], task_envelopes: list[dict[str, Any]]) -> dict[str, Any]:
        validation = self.contracts.validate_dag(dag)
        if not validation["valid"]:
            raise MissionError("Invalid task DAG: " + "; ".join(validation["errors"]))
        mission_id = dag["mission_id"]
        path = self._path(mission_id)
        if path.exists():
            raise MissionError("Mission already exists; create a new mission ID")
        by_id = {item.get("task_id"): item for item in task_envelopes if isinstance(item, dict)}
        dag_ids = {item["task_id"] for item in dag["tasks"]}
        if len(by_id) != len(task_envelopes) or set(by_id) != dag_ids:
            raise MissionError("Task envelopes must map one-to-one to DAG tasks")
        tasks: dict[str, Any] = {}
        for item in task_envelopes:
            result = self.contracts.validate("task_envelope", item)
            if not result["valid"]:
                raise MissionError(f"Invalid task envelope {item.get('task_id')}: " + "; ".join(result["errors"]))
            if item["mission_id"] != mission_id:
                raise MissionError("Task envelope mission_id mismatch")
            if item["assigned_agent_id"] not in self.agent_ids:
                raise MissionError("Task assigned to an unregistered agent")
            dag_task = next(task for task in dag["tasks"] if task["task_id"] == item["task_id"])
            if set(item["depends_on"]) != set(dag_task["depends_on"]):
                raise MissionError("Task envelope dependencies differ from DAG")
            tasks[item["task_id"]] = {
                "envelope": item, "state": "queued", "run_id": None,
                "output": None, "error": None, "review": "not_started",
            }
        record = {"mission_id": mission_id, "version": 1, "concurrency_limit": dag["concurrency_limit"],
                  "fail_fast": dag["fail_fast"], "created_at": _now(), "updated_at": _now(),
                  "tasks": tasks, "events": [{"event": "mission_created", "at": _now()}]}
        self._write(path, record)
        return record

    def get_mission(self, mission_id: str) -> dict[str, Any]:
        return self._read(mission_id)

    def ready_tasks(self, mission_id: str) -> list[str]:
        record = self._read(mission_id)
        changed = False
        blocked_states = {"failed", "cancelled", "blocked", "stale"}
        # Iterate to a fixed point: persisted task order is not guaranteed to be
        # topological. Invalidate already-approved descendants as well as queued work.
        while True:
            affected = []
            for task_id, task in record["tasks"].items():
                if task["state"] not in {"queued", "review", "approved", "running"}:
                    continue
                if task["state"] == "running" and task.get("cancel_requested"):
                    continue
                dependencies = task["envelope"]["depends_on"]
                if any(record["tasks"][dep]["state"] in blocked_states for dep in dependencies):
                    affected.append(task_id)
            if not affected:
                break
            for task_id in affected:
                task = record["tasks"][task_id]
                if task["state"] == "running":
                    if not task.get("cancel_requested"):
                        task["cancel_requested"] = True
                        record["events"].append({"event": "task_cancel_requested",
                                                 "task_id": task_id, "at": _now()})
                    changed = True
                    continue
                if task["state"] == "review" and task.get("run_id"):
                    self.runs.transition(task["run_id"], "cancelled", actor_id="studio-orchestrator",
                                         actor_role="system", note="Dependency became invalid before review completed.")
                    task["state"] = "blocked"
                    task["review"] = "blocked_by_dependency"
                    record["events"].append({"event": "task_blocked", "task_id": task_id, "at": _now()})
                elif task["state"] == "approved":
                    if task.get("run_id"):
                        self.runs.transition(task["run_id"], "stale", actor_id="studio-orchestrator",
                                             actor_role="system", note="An upstream approved result became stale.")
                    task["state"] = "stale"
                    task["review"] = "stale"
                    task["review_note"] = "An upstream dependency became stale or blocked."
                    record["events"].append({"event": "task_marked_stale", "task_id": task_id, "at": _now()})
                else:
                    task["state"] = "blocked"
                    task["review"] = "blocked_by_dependency"
                    record["events"].append({"event": "task_blocked", "task_id": task_id, "at": _now()})
                changed = True
            if not changed:
                break
        if changed:
            record["updated_at"] = _now()
            self._write(self._path(mission_id), record)
        if record["fail_fast"] and any(t["state"] == "failed" for t in record["tasks"].values()):
            return []
        ready = []
        for task_id, task in record["tasks"].items():
            if task["state"] != "queued":
                continue
            dependencies = task["envelope"]["depends_on"]
            if all(record["tasks"][dep]["state"] == "approved" for dep in dependencies):
                ready.append(task_id)
        return ready

    def cancel_task(self, mission_id: str, task_id: str, *, reviewer_id: str, note: str) -> dict[str, Any]:
        if not reviewer_id.strip() or not note.strip():
            raise MissionError("Owner identity and cancellation note are required")
        record = self._read(mission_id)
        task = record["tasks"].get(task_id)
        if not task or task["state"] not in {"queued", "review"}:
            raise MissionError("Only queued or review-held tasks can be cancelled safely")
        if task["state"] == "review" and task.get("run_id"):
            self.runs.transition(task["run_id"], "cancelled", actor_id=reviewer_id,
                                 actor_role="owner", owner_approved=True, note=note)
        task["state"] = "cancelled"
        task["review"] = "cancelled"
        task["review_note"] = note
        record["events"].append({"event": "task_cancelled", "task_id": task_id,
                                 "reviewer_id": reviewer_id, "at": _now()})
        record["updated_at"] = _now()
        self._write(self._path(mission_id), record)
        return record

    def mark_task_stale(self, mission_id: str, task_id: str, *, reviewer_id: str, reason: str) -> dict[str, Any]:
        if not reviewer_id.strip() or not reason.strip():
            raise MissionError("Owner identity and stale reason are required")
        record = self._read(mission_id)
        task = record["tasks"].get(task_id)
        if not task or task["state"] != "approved":
            raise MissionError("Only an approved task can be invalidated as stale")
        if task.get("run_id"):
            self.runs.transition(task["run_id"], "stale", actor_id=reviewer_id,
                                 actor_role="owner", note=reason)
        task["state"] = "stale"
        task["review"] = "stale"
        task["review_note"] = reason
        record["events"].append({"event": "task_marked_stale", "task_id": task_id,
                                 "reviewer_id": reviewer_id, "at": _now()})
        record["updated_at"] = _now()
        self._write(self._path(mission_id), record)
        return record

    def _dispatch_one(self, mission_id: str, task: dict[str, Any],
                      context_text: str, external_context_approved: bool, run_id: str) -> dict[str, Any]:
        if self.provider is None:
            raise MissionError("Nemotron provider is not configured")
        envelope = task
        task_id = envelope["task_id"]
        self.runs.create_run(run_id, mission_id, task_id, approval_required=True)
        self.runs.transition(run_id, "ready", actor_id="studio-orchestrator")
        self.runs.transition(run_id, "running", actor_id=envelope["assigned_agent_id"])

        def cancelled_result() -> dict[str, Any]:
            self.runs.transition(run_id, "cancelled", actor_id="studio-orchestrator",
                                 actor_role="system", note="An upstream dependency became invalid.")
            return {"task_id": task_id, "run_id": run_id, "state": "cancelled",
                    "error": "dependency_invalidated"}

        def cancellation_requested() -> bool:
            latest = self._read(mission_id)
            current = latest["tasks"].get(task_id, {})
            return bool(current.get("cancel_requested"))

        if cancellation_requested():
            return cancelled_result()
        system = _AGENT_BRIEFS.get(envelope["assigned_agent_id"], "You are a specialist production agent.")
        system += (
            "\nReturn one JSON object with keys: summary, proposed_actions, risks, "
            "acceptance_checks, unresolved_questions. Actions are proposals only. "
            "Never include executable code, shell commands, secrets, or claim tests ran."
        )
        user = {
            "task": {key: envelope[key] for key in (
                "task_id", "task_type", "title", "objective", "acceptance_criteria",
                "write_scope", "resource_budget", "output_contract"
            )},
            "approved_context": context_text,
            "context_policy": "Only the explicitly supplied context above is approved for this request."
        }
        try:
            response = self.provider.generate(
                [{"role": "system", "content": system},
                 {"role": "user", "content": json.dumps(user, ensure_ascii=False)}],
                response_format="json_object",
                max_output_tokens=envelope["resource_budget"]["max_output_tokens"],
                approved_external_context=external_context_approved,
            )
            if cancellation_requested():
                return cancelled_result()
            if envelope["output_contract"].get("schema_id") != "proposal.v1":
                raise MissionError("Unsupported task output contract")
            validation = self.contracts.validate_agent_proposal(response.get("json"))
            if not validation["valid"]:
                self.runs.transition(run_id, "failed", actor_id="studio-orchestrator",
                                     note="Nemotron proposal failed the local output contract.")
                return {"task_id": task_id, "run_id": run_id, "state": "failed",
                        "error": "invalid_proposal"}
            self.runs.transition(run_id, "waiting_approval", actor_id=envelope["assigned_agent_id"],
                                 note="Validated model proposal recorded; awaiting independent owner review.")
            if cancellation_requested():
                return cancelled_result()
            return {"task_id": task_id, "run_id": run_id, "state": "review",
                    "output": response["json"], "usage": response["usage"],
                    "provider_id": response["provider_id"], "model_id": response["model_id"]}
        except Exception as exc:
            try:
                self.runs.transition(run_id, "failed", actor_id="studio-orchestrator",
                                     note=f"Provider task failed: {getattr(exc, 'code', 'provider_error')}")
            except Exception:
                pass
            return {"task_id": task_id, "run_id": run_id, "state": "failed",
                    "error": getattr(exc, "code", "provider_error")}

    def dispatch_ready(self, mission_id: str, *, context_by_task: dict[str, str] | None = None,
                       external_context_approved: bool = False) -> dict[str, Any]:
        """Dispatch one bounded wave; results remain in review until owner approval."""
        if self.provider is None:
            raise MissionError("Nemotron provider is not configured")
        record = self._read(mission_id)
        ready = self.ready_tasks(mission_id)
        capacity = min(record["concurrency_limit"], 4)
        selected = ready[:capacity]
        if not selected:
            return record
        context_by_task = context_by_task or {}
        if any(context_by_task.get(task_id) for task_id in selected) and not external_context_approved:
            raise MissionError("Non-empty project context requires explicit approval before hosted inference")
        for task_id in selected:
            task = record["tasks"][task_id]
            task["attempt"] = int(task.get("attempt", 0)) + 1
            task["run_id"] = (task["envelope"]["correlation_id"] if task["attempt"] == 1
                              else task["envelope"]["correlation_id"] + "-rev-" + str(task["attempt"]))
            task["state"] = "running"
            task["review"] = "pending"
        record["updated_at"] = _now()
        self._write(self._path(mission_id), record)
        results = []
        with ThreadPoolExecutor(max_workers=capacity) as pool:
            futures = {
                pool.submit(self._dispatch_one, mission_id, record["tasks"][task_id]["envelope"],
                            context_by_task.get(task_id, ""), external_context_approved,
                            record["tasks"][task_id]["run_id"]): task_id
                for task_id in selected
            }
            for future in as_completed(futures):
                results.append(future.result())
        record = self._read(mission_id)
        # Re-read after workers finish so concurrent stale/cancel requests are not overwritten.
        record = self._read(mission_id)
        for result in results:
            task = record["tasks"][result["task_id"]]
            task.update({key: value for key, value in result.items() if key != "task_id"})
            if result["state"] == "review" and task.get("cancel_requested"):
                self.runs.transition(result["run_id"], "cancelled", actor_id="studio-orchestrator",
                                     actor_role="system", note="An upstream dependency became invalid before result persistence.")
                task["state"] = "blocked"
                task["review"] = "blocked_by_dependency"
                task.pop("cancel_requested", None)
                event_state = "blocked"
            elif result["state"] == "review":
                task["state"] = "review"
                task["review"] = "awaiting_owner"
                event_state = "review"
            elif result["state"] == "cancelled":
                task["state"] = "blocked"
                task["review"] = "blocked_by_dependency"
                task.pop("cancel_requested", None)
                event_state = "blocked"
            else:
                task["state"] = "failed"
                task["review"] = "blocked"
                event_state = "failed"
            record["events"].append({"event": "task_" + event_state, "task_id": result["task_id"], "at": _now()})
        record["updated_at"] = _now()
        self._write(self._path(mission_id), record)
        self.ready_tasks(mission_id)
        return self._read(mission_id)

    def decide_task(self, mission_id: str, task_id: str, decision: str, *,
                    reviewer_id: str, note: str = "") -> dict[str, Any]:
        if decision not in {"approve", "request_revision", "reject"}:
            raise MissionError("Decision must be approve, request_revision or reject")
        record = self._read(mission_id)
        task = record["tasks"].get(task_id)
        if not task or task["state"] != "review" or not task.get("run_id"):
            raise MissionError("Task is not awaiting owner review")
        target = {"approve": "succeeded", "request_revision": "ready", "reject": "failed"}[decision]
        self.runs.transition(task["run_id"], target, actor_id=reviewer_id, actor_role="owner",
                             owner_approved=decision == "approve", note=note)
        task["state"] = "approved" if decision == "approve" else ("queued" if decision == "request_revision" else "failed")
        task["review"] = decision
        task["review_note"] = note
        record["events"].append({"event": "task_" + decision, "task_id": task_id, "reviewer_id": reviewer_id, "at": _now()})
        record["updated_at"] = _now()
        self._write(self._path(mission_id), record)
        return record
