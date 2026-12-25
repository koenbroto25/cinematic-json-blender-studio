from __future__ import annotations

import tempfile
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


class MissionOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.provider = FakeProvider()
        self.service = MissionOrchestrator(Path(self.temp.name), self.provider)
    def tearDown(self):
        self.temp.cleanup()

    def test_dag_dispatch_and_owner_review_gate(self):
        dag = {"mission_id": "mission-1", "concurrency_limit": 2, "fail_fast": True,
               "tasks": [{"task_id": "task-a", "depends_on": []},
                         {"task_id": "task-b", "depends_on": ["task-a"]}]}
        self.service.create_mission(dag, [envelope(task="task-a"), envelope(task="task-b", deps=["task-a"])])
        self.assertEqual(["task-a"], self.service.ready_tasks("mission-1"))
        record = self.service.dispatch_ready("mission-1")
        self.assertEqual("review", record["tasks"]["task-a"]["state"])
        self.assertEqual([], self.service.ready_tasks("mission-1"))
        self.service.decide_task("mission-1", "task-a", "approve", reviewer_id="owner", note="Reviewed")
        self.assertEqual(["task-b"], self.service.ready_tasks("mission-1"))
        self.assertEqual("succeeded", self.service.runs.get("run-task-a")["state"])

    def test_mission_rejects_invalid_dag_and_unregistered_agent(self):
        with self.assertRaises(MissionError):
            self.service.create_mission({"mission_id": "bad", "concurrency_limit": 1,
                                         "fail_fast": True, "tasks": [{"task_id": "a", "depends_on": ["missing"]}]},
                                        [envelope(mission="bad", task="a")])
        with self.assertRaises(MissionError):
            self.service.create_mission({"mission_id": "bad-agent", "concurrency_limit": 1,
                                         "fail_fast": True, "tasks": [{"task_id": "task-x", "depends_on": []}]},
                                        [envelope(mission="bad-agent", task="task-x", agent="root")])

    def test_provider_absence_does_not_fake_progress(self):
        service = MissionOrchestrator(Path(self.temp.name) / "other", None)
        dag = {"mission_id": "mission-empty", "concurrency_limit": 1, "fail_fast": True,
               "tasks": [{"task_id": "task-a", "depends_on": []}]}
        service.create_mission(dag, [envelope(mission="mission-empty")])
        with self.assertRaises(MissionError):
            service.dispatch_ready("mission-empty")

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
