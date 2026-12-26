from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path

from cinematic_studio.ai.orchestrator import MissionError, MissionOrchestrator


class FakeProvider:
    def __init__(self):
        self.calls = []
    def generate(self, messages, **kwargs):
        self.calls.append((messages, kwargs))
        return {"provider_id": "nvidia_nim", "model_id": "mock-nemotron",
                "json": {"summary": "proposal", "proposed_actions": [], "risks": [],
                         "acceptance_checks": ["review"], "unresolved_questions": []},
                "usage": {"total_tokens": 9}}


def envelope(mission="mission-1", task="task-a", agent="python_engineer", deps=None):
    return {
        "task_id": task, "mission_id": mission, "task_type": "python_implementation",
        "assigned_agent_id": agent, "title": "Bounded task", "objective": "Inspect a bounded task.",
        "depends_on": deps or [], "output_contract": {"schema_id": "proposal.v1", "version": "1.0.0"},
        "acceptance_criteria": ["Proposal is valid."], "priority": "normal", "status": "queued",
        "write_scope": ["cinematic_studio/ai"],
        "resource_budget": {"max_agent_turns": 2, "max_input_tokens": 4000,
                            "max_output_tokens": 1000, "max_tool_calls": 5, "timeout_seconds": 30},
        "created_at": "2026-12-25T12:00:00Z", "correlation_id": f"run-{task}",
    }


def mission_plan(mission="mission-1"):
    dag = {"mission_id": mission, "concurrency_limit": 2, "fail_fast": True,
           "tasks": [{"task_id": "task-a", "depends_on": []},
                     {"task_id": "task-b", "depends_on": ["task-a"]}]}
    return dag, [envelope(mission=mission, task="task-a"),
                 envelope(mission=mission, task="task-b", deps=["task-a"])]


class MissionOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.provider = FakeProvider()
        self.service = MissionOrchestrator(Path(self.temp.name), self.provider)
    def tearDown(self):
        self.temp.cleanup()

    def test_restart_requeues_interrupted_run_with_a_new_attempt_id(self):
        dag, tasks = mission_plan()
        self.service.create_mission(dag, tasks)
        self.service.runs.create_run("run-task-a", "mission-1", "task-a")
        self.service.runs.transition("run-task-a", "ready", actor_id="studio-orchestrator")
        self.service.runs.transition("run-task-a", "running", actor_id="python_engineer")
        mission_path = Path(self.temp.name) / "agent-missions" / "mission-1.json"
        record = json.loads(mission_path.read_text(encoding="utf-8"))
        task = record["tasks"]["task-a"]
        task.update({"state": "running", "attempt": 1, "run_id": "run-task-a", "review": "pending"})
        mission_path.write_text(json.dumps(record), encoding="utf-8")

        restarted = MissionOrchestrator(Path(self.temp.name), self.provider)
        recovered = restarted.get_mission("mission-1")["tasks"]["task-a"]
        self.assertEqual("queued", recovered["state"])
        self.assertIsNone(recovered["run_id"])
        self.assertEqual("failed", restarted.runs.get("run-task-a")["state"])

        result = restarted.dispatch_ready("mission-1")
        retried = result["tasks"]["task-a"]
        self.assertEqual("review", retried["state"])
        self.assertEqual(2, retried["attempt"])
        self.assertEqual("run-task-a-rev-2", retried["run_id"])
        self.assertEqual("waiting_approval", restarted.runs.get("run-task-a-rev-2")["state"])

    def test_create_mission_and_dependency_readiness(self):
        dag, tasks = mission_plan()
        self.service.create_mission(dag, tasks)
        self.assertEqual(["task-a"], self.service.ready_tasks("mission-1"))

    def test_dispatch_records_proposal_and_waits_for_owner_review(self):
        dag, tasks = mission_plan()
        self.service.create_mission(dag, tasks)
        record = self.service.dispatch_ready("mission-1")
        self.assertEqual("review", record["tasks"]["task-a"]["state"])
        self.assertEqual("waiting_approval", self.service.runs.get("run-task-a")["state"])
        self.assertEqual([], self.service.ready_tasks("mission-1"))

    def test_owner_approval_unlocks_dependent_task(self):
        dag, tasks = mission_plan()
        self.service.create_mission(dag, tasks)
        self.service.dispatch_ready("mission-1")
        self.service.decide_task("mission-1", "task-a", "approve", reviewer_id="owner", note="Reviewed")
        self.assertEqual("succeeded", self.service.runs.get("run-task-a")["state"])
        self.assertEqual(["task-b"], self.service.ready_tasks("mission-1"))

    def test_mission_rejects_invalid_dag_and_unregistered_agent(self):
        with self.assertRaises(MissionError):
            self.service.create_mission({"mission_id": "bad", "concurrency_limit": 1,
                                         "fail_fast": True, "tasks": [{"task_id": "a", "depends_on": ["missing"]}]},
                                        [envelope(mission="bad", task="a")])
        with self.assertRaises(MissionError):
            self.service.create_mission({"mission_id": "bad-agent", "concurrency_limit": 1,
                                         "fail_fast": True, "tasks": [{"task_id": "task-x", "depends_on": []}]},
                                        [envelope(mission="bad-agent", task="task-x", agent="root")])


    def test_invalid_or_executable_model_proposal_is_failed_before_review(self):
        class UnsafeProvider:
            def generate(self, messages, **kwargs):
                return {"provider_id": "nvidia_nim", "model_id": "mock-nemotron",
                        "json": {"summary": "proposal", "proposed_actions": [],
                                 "risks": [], "acceptance_checks": ["review"],
                                 "unresolved_questions": [], "command": "do-not-run"},
                        "usage": {"total_tokens": 9}}
        service = MissionOrchestrator(Path(self.temp.name) / "unsafe", UnsafeProvider())
        dag, tasks = mission_plan("unsafe-proposal")
        service.create_mission(dag, tasks)
        record = service.dispatch_ready("unsafe-proposal")
        task = record["tasks"]["task-a"]
        self.assertEqual("failed", task["state"])
        self.assertEqual("invalid_proposal", task["error"])
        self.assertEqual("failed", service.runs.get("run-task-a")["state"])
        self.assertIsNone(task["output"])

    def test_provider_absence_does_not_fake_progress(self):
        service = MissionOrchestrator(Path(self.temp.name) / "other", None)
        dag = {"mission_id": "mission-empty", "concurrency_limit": 1, "fail_fast": True,
               "tasks": [{"task_id": "task-a", "depends_on": []}]}
        service.create_mission(dag, [envelope(mission="mission-empty")])
        with self.assertRaises(MissionError):
            service.dispatch_ready("mission-empty")



    def test_stale_approved_dependency_invalidates_approved_descendants(self):
        mission = "stale-approved-chain"
        dag = {"mission_id": mission, "concurrency_limit": 1, "fail_fast": False,
               "tasks": [
                   {"task_id": "task-a", "depends_on": []},
                   {"task_id": "task-b", "depends_on": ["task-a"]},
                   {"task_id": "task-c", "depends_on": ["task-b"]},
               ]}
        tasks = [envelope(mission=mission, task="task-a"),
                 envelope(mission=mission, task="task-b", deps=["task-a"]),
                 envelope(mission=mission, task="task-c", deps=["task-b"])]
        self.service.create_mission(dag, tasks)
        self.service.dispatch_ready(mission)
        self.service.decide_task(mission, "task-a", "approve", reviewer_id="owner", note="Approved")
        self.service.dispatch_ready(mission)
        self.service.decide_task(mission, "task-b", "approve", reviewer_id="owner", note="Approved")
        self.service.mark_task_stale(mission, "task-a", reviewer_id="owner", reason="Source changed")
        self.assertEqual([], self.service.ready_tasks(mission))
        record = self.service.get_mission(mission)
        self.assertEqual("stale", record["tasks"]["task-b"]["state"])
        self.assertEqual("blocked", record["tasks"]["task-c"]["state"])
        self.assertEqual("stale", self.service.runs.get("run-task-b")["state"])

    def test_stale_dependency_cancels_review_held_descendant(self):
        mission = "stale-review-chain"
        dag, tasks = mission_plan(mission)
        self.service.create_mission(dag, tasks)
        self.service.dispatch_ready(mission)
        self.service.decide_task(mission, "task-a", "approve", reviewer_id="owner", note="Approved")
        self.service.dispatch_ready(mission)
        self.assertEqual("review", self.service.get_mission(mission)["tasks"]["task-b"]["state"])
        self.service.mark_task_stale(mission, "task-a", reviewer_id="owner", reason="Input changed")
        self.assertEqual([], self.service.ready_tasks(mission))
        self.assertEqual("blocked", self.service.get_mission(mission)["tasks"]["task-b"]["state"])
        self.assertEqual("cancelled", self.service.runs.get("run-task-b")["state"])

    def test_stale_dependency_cancels_in_flight_inference(self):
        mission = "stale-running-chain"
        dag, tasks = mission_plan(mission)
        self.service.create_mission(dag, tasks)
        self.service.dispatch_ready(mission)
        self.service.decide_task(mission, "task-a", "approve", reviewer_id="owner", note="Approved")
        started = threading.Event()
        release = threading.Event()

        class BlockingProvider:
            def generate(self, messages, **kwargs):
                started.set()
                if not release.wait(5):
                    raise TimeoutError("test provider release timed out")
                return {"provider_id": "nvidia_nim", "model_id": "mock-nemotron",
                        "json": {"summary": "Safe proposal", "proposed_actions": [],
                                 "risks": [], "acceptance_checks": ["review"],
                                 "unresolved_questions": []},
                        "usage": {"total_tokens": 8}}

        self.service.provider = BlockingProvider()
        outcome = {}
        worker = threading.Thread(target=lambda: outcome.setdefault("record", self.service.dispatch_ready(mission)))
        worker.start()
        self.assertTrue(started.wait(5), "provider did not start")
        self.service.mark_task_stale(mission, "task-a", reviewer_id="owner", reason="Input changed")
        self.service.ready_tasks(mission)
        release.set()
        worker.join(5)
        self.assertFalse(worker.is_alive(), "dispatch worker did not finish")
        record = self.service.get_mission(mission)
        self.assertEqual("blocked", record["tasks"]["task-b"]["state"])
        self.assertEqual("cancelled", self.service.runs.get("run-task-b")["state"])

    def test_owner_cancellation_blocks_dependent_tasks(self):
        dag, tasks = mission_plan()
        self.service.create_mission(dag, tasks)
        self.service.cancel_task("mission-1", "task-a", reviewer_id="owner", note="Scope changed")
        self.assertEqual("cancelled", self.service.get_mission("mission-1")["tasks"]["task-a"]["state"])
        self.assertEqual([], self.service.ready_tasks("mission-1"))
        self.assertEqual("blocked", self.service.get_mission("mission-1")["tasks"]["task-b"]["state"])


    def test_dependency_blocking_reaches_fixed_point_when_task_order_is_not_topological(self):
        mission = "reverse-order"
        dag = {"mission_id": mission, "concurrency_limit": 2, "fail_fast": False,
               "tasks": [
                   {"task_id": "task-a", "depends_on": []},
                   {"task_id": "task-b", "depends_on": ["task-a"]},
                   {"task_id": "task-c", "depends_on": ["task-b"]},
               ]}
        tasks = [
            envelope(mission=mission, task="task-a"),
            envelope(mission=mission, task="task-c", deps=["task-b"]),
            envelope(mission=mission, task="task-b", deps=["task-a"]),
        ]
        self.service.create_mission(dag, tasks)
        self.service.cancel_task(mission, "task-a", reviewer_id="owner", note="Cancelled")
        self.assertEqual([], self.service.ready_tasks(mission))
        record = self.service.get_mission(mission)
        self.assertEqual("blocked", record["tasks"]["task-b"]["state"])
        self.assertEqual("blocked", record["tasks"]["task-c"]["state"])

    def test_owner_can_cancel_review_held_run(self):
        dag, tasks = mission_plan()
        self.service.create_mission(dag, tasks)
        self.service.dispatch_ready("mission-1")
        self.service.cancel_task("mission-1", "task-a", reviewer_id="owner", note="Proposal no longer needed")
        self.assertEqual("cancelled", self.service.runs.get("run-task-a")["state"])

    def test_stale_approved_task_blocks_downstream_dispatch(self):
        dag, tasks = mission_plan()
        self.service.create_mission(dag, tasks)
        self.service.dispatch_ready("mission-1")
        self.service.decide_task("mission-1", "task-a", "approve", reviewer_id="owner", note="Reviewed")
        self.assertEqual(["task-b"], self.service.ready_tasks("mission-1"))
        self.service.mark_task_stale("mission-1", "task-a", reviewer_id="owner", reason="Input asset hash changed")
        self.assertEqual([], self.service.ready_tasks("mission-1"))
        self.assertEqual("blocked", self.service.get_mission("mission-1")["tasks"]["task-b"]["state"])

    def test_task_context_is_passed_only_with_explicit_external_approval(self):
        dag = {"mission_id": "mission-context", "concurrency_limit": 1, "fail_fast": True,
               "tasks": [{"task_id": "task-a", "depends_on": []}]}
        service = MissionOrchestrator(Path(self.temp.name) / "context", self.provider)
        service.create_mission(dag, [envelope(mission="mission-context")])
        with self.assertRaises(MissionError):
            service.dispatch_ready("mission-context", context_by_task={"task-a": "private brief"})
        self.assertEqual([], self.provider.calls)
        service.dispatch_ready("mission-context", context_by_task={"task-a": "approved brief"}, external_context_approved=True)
        self.assertTrue(self.provider.calls[0][1]["approved_external_context"])
