from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cinematic_studio.ai.tool_gateway import ToolGateway, ToolGatewayError


def request(operation, paths, args, agent="python_engineer"):
    return {
        "request_id": "request-1", "correlation_id": "mission-1", "agent_id": agent,
        "operation": operation,
        "workspace_scope": {"workspace_id": "workspace-1", "relative_paths": paths,
                            "authorized_paths": ["tests"]},
        "arguments": args, "requested_at": "2026-12-25T12:00:00Z",
        "authorization": {"principal_type": "agent", "owner_approved": False,
                          "grant_id": None, "approved_by": None, "approved_at": None},
    }


class ToolGatewayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "tests").mkdir()
        (self.root / "tests" / "sample.txt").write_text("approved text", encoding="utf-8")
        self.gateway = ToolGateway(self.root)
    def tearDown(self):
        self.temp.cleanup()

    def test_repository_read_is_confined_to_authorized_paths(self):
        result = self.gateway.execute(request("repository.read", ["tests/sample.txt"],
                                               {"path": "tests/sample.txt"}))
        self.assertEqual("approved text", result["data"]["content"])
        with self.assertRaises(ToolGatewayError):
            self.gateway.execute(request("repository.read", ["README.md"], {"path": "README.md"}))

    def test_patch_proposal_is_staged_but_never_applied(self):
        result = self.gateway.execute(request("patch.propose", ["tests/sample.txt"],
            {"path": "tests/sample.txt", "patch_text": "--- a/sample.txt\n+++ b/sample.txt\n"}))
        self.assertFalse(result["data"]["applied"])
        self.assertEqual("approved text", (self.root / "tests/sample.txt").read_text())
        self.assertTrue((self.root / result["data"]["artifact"]).is_file())

    def test_path_traversal_and_unregistered_operations_fail_closed(self):
        with self.assertRaises(ToolGatewayError):
            self.gateway.execute(request("repository.read", ["tests"], {"path": "../README.md"}))
        with self.assertRaises(ToolGatewayError):
            self.gateway.execute(request("task.dispatch", ["tests"], {}))

    def test_test_runner_uses_only_registered_profile(self):
        self.gateway._run_tests = lambda profile: {"status": "passed", "returncode": 0, "command_profile": profile}
        result = self.gateway.execute(request("tests.run", ["tests"], {"profile": "contracts"}))
        self.assertEqual("passed", result["status"])
        strict_gateway = ToolGateway(self.root)
        with self.assertRaises(ToolGatewayError):
            strict_gateway.execute(request("tests.run", ["tests"], {"profile": "arbitrary-command"}))

