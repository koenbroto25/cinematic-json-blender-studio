from __future__ import annotations
import tempfile
import threading
import unittest
from pathlib import Path
from cinematic_studio.ai.run_state import AgentRunStateError, AgentRunStateStore, WorkspaceFileLockManager, WorkspaceLockConflict
from cinematic_studio.core.schema import ProductionContract

ROOT = Path(__file__).resolve().parents[1]

class AgentRunStateTests(unittest.TestCase):
    def test_approval_gate_and_durable_transitions(self):
        with tempfile.TemporaryDirectory() as temp:
            store = AgentRunStateStore(Path(temp))
            run = store.create_run("run-1","mission-1","task-1",approval_required=True)
            self.assertEqual("queued",run["state"])
            store.transition("run-1","ready",actor_id="orchestrator")
            running = store.transition("run-1","running",actor_id="python-engineer")
            self.assertEqual(1,running["attempt"])
            store.transition("run-1","waiting_approval",actor_id="qa-agent")
            with self.assertRaises(AgentRunStateError):
                store.transition("run-1","succeeded",actor_id="python-engineer",owner_approved=True)
            approved=store.transition("run-1","succeeded",actor_id="project-owner",actor_role="owner",owner_approved=True,note="Reviewed")
            self.assertEqual("approved",approved["decision"]["status"])
            restored=AgentRunStateStore(Path(temp)).get("run-1")
            self.assertEqual("succeeded",restored["state"])
            self.assertEqual(5,len(restored["event_log"]))

    def test_invalid_transitions_and_terminal_states_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            store=AgentRunStateStore(Path(temp))
            store.create_run("run-2","mission-1","task-2",approval_required=False)
            with self.assertRaises(AgentRunStateError):
                store.transition("run-2","succeeded",actor_id="agent")
            store.transition("run-2","ready",actor_id="orchestrator")
            store.transition("run-2","running",actor_id="agent")
            store.transition("run-2","succeeded",actor_id="agent")
            with self.assertRaises(AgentRunStateError):
                store.transition("run-2","running",actor_id="agent")

    def test_only_owner_can_request_revision_after_review(self):
        with tempfile.TemporaryDirectory() as temp:
            store=AgentRunStateStore(Path(temp))
            store.create_run("run-3","mission-1","task-3")
            store.transition("run-3","ready",actor_id="orchestrator")
            store.transition("run-3","running",actor_id="agent")
            store.transition("run-3","waiting_approval",actor_id="qa")
            with self.assertRaises(AgentRunStateError):
                store.transition("run-3","ready",actor_id="qa")
            revised=store.transition("run-3","ready",actor_id="owner",actor_role="owner",note="Changes requested")
            self.assertEqual("changes_requested",revised["decision"]["status"])

class WorkspaceLockTests(unittest.TestCase):
    def test_same_path_cannot_be_locked_twice_and_releases(self):
        with tempfile.TemporaryDirectory() as temp:
            manager=WorkspaceFileLockManager(Path(temp))
            with manager.hold("src/module.py",owner_id="task-a"):
                with self.assertRaises(WorkspaceLockConflict):
                    with manager.hold("src/module.py",owner_id="task-b"):
                        pass
            with manager.hold("src/module.py",owner_id="task-c"):
                pass


    def test_same_path_lock_conflicts_across_threads(self):
        with tempfile.TemporaryDirectory() as temp:
            manager=WorkspaceFileLockManager(Path(temp))
            entered=threading.Event()
            release=threading.Event()
            errors=[]
            def holder():
                try:
                    with manager.hold("shared/target.py",owner_id="task-holder"):
                        entered.set()
                        release.wait(3)
                except Exception as exc:
                    errors.append(exc)
            thread=threading.Thread(target=holder)
            thread.start()
            self.assertTrue(entered.wait(2))
            with self.assertRaises(WorkspaceLockConflict):
                with manager.hold("shared/target.py",owner_id="task-contender"):
                    pass
            release.set()
            thread.join(3)
            self.assertFalse(thread.is_alive())
            self.assertEqual([],errors)
            with manager.hold("shared/target.py",owner_id="task-after-release"):
                pass

    def test_lock_rejects_traversal_absolute_and_dot_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            manager=WorkspaceFileLockManager(Path(temp))
            for value in ("../outside.py","/tmp/outside.py",".","src/../outside.py"):
                with self.assertRaises(AgentRunStateError):
                    with manager.hold(value,owner_id="task"):
                        pass

    def test_distinct_paths_can_be_locked_in_parallel(self):
        with tempfile.TemporaryDirectory() as temp:
            manager=WorkspaceFileLockManager(Path(temp))
            entered=threading.Event()
            release=threading.Event()
            errors=[]
            def first():
                try:
                    with manager.hold("src/a.py",owner_id="task-a"):
                        entered.set()
                        release.wait(3)
                except Exception as exc:
                    errors.append(exc)
            thread=threading.Thread(target=first)
            thread.start()
            self.assertTrue(entered.wait(2))
            with manager.hold("src/b.py",owner_id="task-b"):
                pass
            with self.assertRaises(WorkspaceLockConflict):
                with manager.hold("src/a.py",owner_id="task-c"):
                    pass
            release.set()
            thread.join(3)
            self.assertFalse(thread.is_alive())
            self.assertEqual([],errors)

class LegacyCompatibilityTests(unittest.TestCase):
    def test_existing_production_json_fixtures_remain_valid(self):
        contract=ProductionContract()
        for fixture in ("production-valid.json","production-valid-minimal.json","production-valid-complex.json"):
            payload=__import__("json").loads((ROOT/"tests"/"fixtures"/fixture).read_text(encoding="utf-8"))
            self.assertTrue(contract.is_valid(payload),fixture)

if __name__=="__main__":
    unittest.main()
