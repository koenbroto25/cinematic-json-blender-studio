from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from cinematic_studio.ai.tool_gateway import ToolGateway, ToolGatewayError
from cinematic_studio.core.sandbox import SandboxUnavailable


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


def approved(grant_id="owner-grant-1"):
    return {"principal_type": "agent", "owner_approved": True, "grant_id": grant_id,
            "approved_by": "owner", "approved_at": "2026-12-25T12:00:00Z"}


PATCH = "--- a/tests/sample.txt\n+++ b/tests/sample.txt\n@@ -1 +1 @@\n-approved text\n+approved text changed\n"


class ToolGatewayTests(unittest.TestCase):
    def setUp(self):
        self.sandbox_builder_patch = patch(
            "cinematic_studio.ai.tool_gateway.build_sandbox_command",
            side_effect=lambda command, workspace: list(command),
        )
        self.sandbox_builder_patch.start()
        self.addCleanup(self.sandbox_builder_patch.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "tests").mkdir()
        (self.root / "tests" / "sample.txt").write_text("approved text\n", encoding="utf-8")
        self.verified_grants = []
        self.gateway = ToolGateway(
            self.root,
            approval_verifier=lambda grant: (
                self.verified_grants.append(dict(grant)) is None
                and grant.get("grant_id") == "owner-grant-1"
                and grant.get("action") in {"patch.apply", "patch.rollback"}
                and grant.get("resource") == "request-1"
                and "principal_type" not in grant
            ),
        )
    def tearDown(self):
        self.temp.cleanup()

    def test_repository_read_is_confined_to_authorized_paths(self):
        result = self.gateway.execute(request("repository.read", ["tests/sample.txt"],
                                               {"path": "tests/sample.txt"}))
        self.assertEqual("approved text\n", result["data"]["content"])
        with self.assertRaises(ToolGatewayError):
            self.gateway.execute(request("repository.read", ["README.md"], {"path": "README.md"}))

    def test_patch_proposal_is_staged_but_never_applied(self):
        result = self.gateway.execute(request("patch.propose", ["tests/sample.txt"],
            {"path": "tests/sample.txt", "patch_text": PATCH}))
        self.assertFalse(result["data"]["applied"])
        self.assertEqual("approved text\n", (self.root / "tests/sample.txt").read_text())
        self.assertTrue((self.root / result["data"]["artifact"]).is_file())

    def test_patch_apply_and_rollback_require_verified_owner_grants(self):
        self.gateway.execute(request("patch.propose", ["tests/sample.txt"],
                                     {"path": "tests/sample.txt", "patch_text": PATCH}))
        apply_request = request("patch.apply", ["tests/sample.txt"], {"patch_id": "request-1"})
        apply_request["authorization"] = approved()
        result = self.gateway.execute(apply_request)
        self.assertEqual("applied", result["status"])
        self.assertEqual("approved text changed\n", (self.root / "tests/sample.txt").read_text())
        rollback_request = request("patch.rollback", ["tests/sample.txt"], {"patch_id": "request-1"})
        rollback_request["authorization"] = approved()
        rolled_back = self.gateway.execute(rollback_request)
        self.assertEqual("reverted", rolled_back["status"])
        self.assertEqual("approved text\n", (self.root / "tests/sample.txt").read_text())


    def test_patch_apply_cannot_expand_the_original_task_scope(self):
        self.gateway.execute(request("patch.propose", ["tests/sample.txt"],
                                     {"path": "tests/sample.txt", "patch_text": PATCH}))
        apply_request = request("patch.apply", ["README.md"], {"patch_id": "request-1"})
        apply_request["authorization"] = approved()
        with self.assertRaises(ToolGatewayError):
            self.gateway.execute(apply_request)
        self.assertEqual("approved text\n", (self.root / "tests/sample.txt").read_text())


    def test_patch_apply_fails_closed_when_target_is_locked_by_another_task(self):
        self.gateway.execute(request("patch.propose", ["tests/sample.txt"],
                                     {"path": "tests/sample.txt", "patch_text": PATCH}))
        apply_request = request("patch.apply", ["tests/sample.txt"], {"patch_id": "request-1"})
        apply_request["authorization"] = approved()
        with self.gateway.locks.hold("tests/sample.txt", owner_id="other-task"):
            with self.assertRaises(ToolGatewayError):
                self.gateway.execute(apply_request)
        self.assertEqual("approved text\n", (self.root / "tests/sample.txt").read_text())

    def test_patch_apply_rejects_stale_target_and_unverified_grant(self):
        self.gateway.execute(request("patch.propose", ["tests/sample.txt"],
                                     {"path": "tests/sample.txt", "patch_text": PATCH}))
        (self.root / "tests/sample.txt").write_text("changed by another process", encoding="utf-8")
        apply_request = request("patch.apply", ["tests/sample.txt"], {"patch_id": "request-1"})
        apply_request["authorization"] = approved("unverified")
        with self.assertRaises(ToolGatewayError):
            self.gateway.execute(apply_request)
        apply_request["authorization"] = approved()
        with self.assertRaises(ToolGatewayError):
            self.gateway.execute(apply_request)
        self.assertEqual("changed by another process", (self.root / "tests/sample.txt").read_text())


    def test_toolgateway_storage_symlink_is_rejected(self):
        outside = self.root.parent / (self.root.name + "-outside")
        outside.mkdir()
        link = self.root / ".agent-toolgateway"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Directory symlinks are not available on this runner")
        try:
            with self.assertRaises(ToolGatewayError):
                ToolGateway(self.root)
        finally:
            link.unlink(missing_ok=True)
            outside.rmdir()

    def test_path_traversal_and_unregistered_operations_fail_closed(self):
        with self.assertRaises(ToolGatewayError):
            self.gateway.execute(request("repository.read", ["tests"], {"path": "../README.md"}))
        with self.assertRaises(ToolGatewayError):
            self.gateway.execute(request("task.dispatch", ["tests"], {}))

    def test_registered_test_runner_does_not_inherit_secrets_or_python_overrides(self):
        observed = {}

        def fake_run(command, **kwargs):
            observed.update(kwargs)
            return subprocess.CompletedProcess(command, 0, "ok", "")

        with patch.dict(os.environ, {
            "OPENAI_API_KEY": "must-not-leak",
            "AWS_SECRET_ACCESS_KEY": "must-not-leak",
            "PYTHONPATH": "/attacker/path",
            "PYTHONHOME": "/attacker/python",
            "HOME": "/private/home",
        }, clear=False), patch("cinematic_studio.ai.tool_gateway.run_bounded", side_effect=fake_run):
            result = self.gateway._run_tests("contracts")

        self.assertEqual("passed", result["status"])
        child_env = observed["env"]
        self.assertNotIn("OPENAI_API_KEY", child_env)
        self.assertNotIn("AWS_SECRET_ACCESS_KEY", child_env)
        self.assertNotIn("PYTHONPATH", child_env)
        self.assertNotIn("PYTHONHOME", child_env)
        self.assertNotIn("HOME", child_env)
        self.assertEqual("1", child_env["PYTHONNOUSERSITE"])
        self.assertEqual("1", child_env["PYTHONSAFEPATH"])
        self.assertTrue(observed["capture_output"])
        self.assertTrue(observed["text"])
        self.assertEqual(self.root.resolve(), Path(observed["cwd"]).resolve())
        self.assertEqual(self.gateway.timeout_seconds, observed["timeout"])

    def test_registered_test_runner_uses_bounded_process_tree_timeout(self):
        with patch(
            "cinematic_studio.ai.tool_gateway.run_bounded",
            side_effect=subprocess.TimeoutExpired(["python", "-m", "unittest"], 7),
        ) as run:
            result = self.gateway._run_tests("contracts")
        self.assertEqual("timeout", result["status"])
        self.assertEqual(self.gateway.timeout_seconds, run.call_args.kwargs["timeout"])
        self.assertFalse(run.call_args.kwargs.get("shell", False))
        self.assertEqual(self.root.resolve(), Path(run.call_args.kwargs["cwd"]).resolve())


    def test_registered_test_runner_fails_closed_before_process_launch_without_sandbox(self):
        with patch(
            "cinematic_studio.ai.tool_gateway.build_sandbox_command",
            side_effect=SandboxUnavailable("Bubblewrap unavailable"),
        ), patch("cinematic_studio.ai.tool_gateway.run_bounded") as run:
            result = self.gateway._run_tests("contracts")
        self.assertEqual("blocked", result["status"])
        self.assertEqual("required-unavailable", result["sandbox"])
        run.assert_not_called()


    @unittest.skipUnless(sys.platform == "win32", "Windows-only required-sandbox integration")
    def test_windows_tool_gateway_blocks_execution_before_process_launch(self):
        self.sandbox_builder_patch.stop()
        with patch("cinematic_studio.ai.tool_gateway.run_bounded") as run:
            result = self.gateway._run_tests("contracts")
        self.assertEqual("blocked", result["status"])
        self.assertEqual("required-unavailable", result["sandbox"])
        run.assert_not_called()

    def test_test_runner_uses_only_registered_profile(self):
        self.gateway._run_tests = lambda profile: {"status": "passed", "returncode": 0, "command_profile": profile}
        result = self.gateway.execute(request("tests.run", ["tests"], {"profile": "contracts"}))
        self.assertEqual("passed", result["status"])
        strict_gateway = ToolGateway(self.root)
        with self.assertRaises(ToolGatewayError):
            strict_gateway.execute(request("tests.run", ["tests"], {"profile": "arbitrary-command"}))
