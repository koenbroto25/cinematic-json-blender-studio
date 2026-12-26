from __future__ import annotations

import os
import signal
import subprocess
import unittest
from unittest.mock import Mock, patch

from cinematic_studio.core.process import ProcessCancelled, run_bounded


class BoundedProcessTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix", "POSIX process-group behavior is tested only on POSIX")
    @patch("cinematic_studio.core.process.os.killpg")
    @patch("cinematic_studio.core.process.subprocess.Popen")
    def test_posix_timeout_kills_process_group_and_raises_timeout(self, popen, killpg):
        process = Mock()
        process.pid = 4321
        process.returncode = -getattr(signal, "SIGKILL", signal.SIGTERM)
        process.poll.return_value = None
        process.communicate.side_effect = [
            subprocess.TimeoutExpired(["renderer"], 2),
            ("partial stdout", "partial stderr"),
        ]
        popen.return_value = process

        with patch("cinematic_studio.core.process.os.name", "posix"):
            with self.assertRaises(subprocess.TimeoutExpired) as caught:
                run_bounded(["renderer"], timeout=2)

        killpg.assert_called_once_with(4321, signal.SIGKILL)
        self.assertEqual(5, process.communicate.call_args.kwargs['timeout'])
        self.assertEqual("partial stdout", caught.exception.output)
        self.assertEqual("partial stderr", caught.exception.stderr)
        self.assertFalse(popen.call_args.kwargs["shell"])
        self.assertTrue(popen.call_args.kwargs["start_new_session"])

    @patch("cinematic_studio.core.process.subprocess.Popen")
    def test_success_returns_completed_process(self, popen):
        process = Mock()
        process.pid = 99
        process.returncode = 0
        process.communicate.return_value = ("ok", "")
        popen.return_value = process

        result = run_bounded(["renderer", "--version"], timeout=5)

        self.assertIsInstance(result, subprocess.CompletedProcess)
        self.assertEqual(0, result.returncode)
        self.assertEqual("ok", result.stdout)

    @patch("cinematic_studio.core.process.subprocess.run")
    @patch("cinematic_studio.core.process.subprocess.Popen")
    def test_windows_timeout_uses_taskkill_tree(self, popen, taskkill):
        process = Mock()
        process.pid = 2468
        process.returncode = 1
        process.poll.return_value = 1
        process.communicate.side_effect = [
            subprocess.TimeoutExpired(["renderer"], 3),
            ("", ""),
        ]
        popen.return_value = process
        taskkill.return_value.returncode = 0

        with patch("cinematic_studio.core.process.os.name", "nt"):
            with self.assertRaises(subprocess.TimeoutExpired):
                run_bounded(["renderer"], timeout=3)

        self.assertEqual(
            ["taskkill", "/PID", "2468", "/T", "/F"],
            taskkill.call_args.args[0],
        )
        self.assertEqual(
            getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
            popen.call_args.kwargs["creationflags"],
        )


    @unittest.skipUnless(os.name == "posix", "POSIX process-group behavior is tested only on POSIX")
    @patch("cinematic_studio.core.process.os.killpg", side_effect=PermissionError("denied"))
    @patch("cinematic_studio.core.process.subprocess.Popen")
    def test_posix_timeout_falls_back_to_direct_child_kill(self, popen, killpg):
        process = Mock()
        process.pid = 4322
        process.returncode = None
        process.poll.return_value = None
        process.communicate.side_effect = [
            subprocess.TimeoutExpired(["renderer"], 2),
            ("", ""),
        ]
        popen.return_value = process

        with patch("cinematic_studio.core.process.os.name", "posix"):
            with self.assertRaises(subprocess.TimeoutExpired):
                run_bounded(["renderer"], timeout=2)

        killpg.assert_called_once_with(4322, signal.SIGKILL)
        process.kill.assert_called_once_with()
        self.assertEqual(5, process.communicate.call_args.kwargs['timeout'])

    @patch("cinematic_studio.core.process.subprocess.run", side_effect=subprocess.TimeoutExpired(["taskkill"], 10))
    @patch("cinematic_studio.core.process.subprocess.Popen")
    def test_windows_timeout_falls_back_when_taskkill_fails(self, popen, taskkill):
        process = Mock()
        process.pid = 2469
        process.returncode = None
        process.poll.return_value = None
        process.communicate.side_effect = [
            subprocess.TimeoutExpired(["renderer"], 3),
            ("", ""),
        ]
        popen.return_value = process

        with patch("cinematic_studio.core.process.os.name", "nt"):
            with self.assertRaises(subprocess.TimeoutExpired):
                run_bounded(["renderer"], timeout=3)

        taskkill.assert_called_once()
        process.kill.assert_called_once_with()
        self.assertEqual(5, process.communicate.call_args.kwargs['timeout'])

    @unittest.skipUnless(os.name == "posix", "POSIX pipe cleanup is tested only on POSIX")
    @patch("cinematic_studio.core.process.subprocess.Popen")
    def test_timeout_pipe_drain_is_bounded_when_descendant_holds_pipe(self, popen):
        process = Mock()
        process.pid = 4323
        process.returncode = None
        process.poll.return_value = None
        process.stdout = Mock()
        process.stderr = Mock()
        process.communicate.side_effect = [
            subprocess.TimeoutExpired(["renderer"], 2),
            subprocess.TimeoutExpired(["renderer"], 5),
        ]
        process.wait.return_value = 0
        popen.return_value = process

        with patch("cinematic_studio.core.process.os.name", "posix"), \
             patch("cinematic_studio.core.process.os.killpg"):
            with self.assertRaises(subprocess.TimeoutExpired):
                run_bounded(["renderer"], timeout=2)

        self.assertEqual(2, process.communicate.call_count)
        self.assertEqual(5, process.communicate.call_args.kwargs["timeout"])
        process.stdout.close.assert_called_once_with()
        process.stderr.close.assert_called_once_with()
        process.wait.assert_called_once_with(timeout=5)

    def test_cooperative_cancellation_terminates_process_tree(self):
        expected_signal = getattr(signal, "SIGKILL", signal.SIGTERM)
        process = Mock()
        process.pid = 5432
        process.returncode = -expected_signal
        process.poll.return_value = None
        process.communicate.return_value = ("", "")
        event = Mock()
        event.is_set.return_value = True
        with patch("cinematic_studio.core.process.subprocess.Popen", return_value=process), \
             patch("cinematic_studio.core.process.os.name", "posix"), \
             patch("cinematic_studio.core.process.os.killpg", create=True) as killpg, \
             patch("cinematic_studio.core.process.signal.SIGKILL", expected_signal, create=True):
            with self.assertRaises(ProcessCancelled):
                run_bounded(["renderer"], timeout=30, cancel_event=event)
        killpg.assert_called_once_with(5432, expected_signal)
        process.communicate.assert_called_once_with(timeout=5)

    def test_non_positive_timeout_is_rejected_before_launch(self):
        with patch("cinematic_studio.core.process.subprocess.Popen") as popen:
            with self.assertRaisesRegex(ValueError, "positive"):
                run_bounded(["renderer"], timeout=0)
        popen.assert_not_called()


    def test_non_finite_timeouts_are_rejected_before_launch(self):
        with patch("cinematic_studio.core.process.subprocess.Popen") as popen:
            for timeout in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(timeout=timeout):
                    with self.assertRaisesRegex(ValueError, "finite and positive"):
                        run_bounded(["renderer"], timeout=timeout)
        popen.assert_not_called()

    def test_empty_or_invalid_command_is_rejected_before_launch(self):
        with patch("cinematic_studio.core.process.subprocess.Popen") as popen:
            for command in ([], ["renderer", ""], ["renderer", None], "renderer", b"renderer"):
                with self.subTest(command=command):
                    with self.assertRaisesRegex(ValueError, "non-empty string"):
                        run_bounded(command, timeout=1)
        popen.assert_not_called()

if __name__ == "__main__":
    unittest.main()
