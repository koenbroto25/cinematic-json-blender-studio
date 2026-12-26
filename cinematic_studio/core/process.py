"""Bounded subprocess execution with best-effort process-tree termination.

Renderer tools are launched without a shell. On POSIX, each child gets a new
session and timeout cleanup kills the entire process group. On Windows,
taskkill /T is used to terminate descendants, with direct-child termination as
a fallback.
"""
from __future__ import annotations

import math
import os
import signal
import subprocess
import time
from threading import Event
from typing import Mapping, Sequence


class ProcessCancelled(RuntimeError):
    """Raised after cooperative cancellation terminates the child process tree."""


def _terminate_process_tree(process: subprocess.Popen) -> None:
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           capture_output=True, text=True, timeout=10, shell=False)
        except (OSError, subprocess.SubprocessError):
            pass
        if process.poll() is None:
            process.kill()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except OSError:
            if process.poll() is None:
                process.kill()


def _drain_after_termination(process: subprocess.Popen):
    try:
        return process.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        for stream_name in ("stdout", "stderr"):
            stream = getattr(process, stream_name, None)
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        return None, None


def run_bounded(
    command: Sequence[str],
    *,
    timeout: float,
    capture_output: bool = True,
    text: bool = True,
    cwd: str | os.PathLike[str] | None = None,
    env: Mapping[str, str] | None = None,
    cancel_event: Event | None = None,
) -> subprocess.CompletedProcess:
    """Run a command with a deadline; cancellation terminates its process tree."""
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Process timeout must be finite and positive")
    # A bare string is itself a Sequence[str]; reject it rather than
    # accidentally treating each character as a separate executable argument.
    if isinstance(command, (str, bytes)) or not command:
        raise ValueError("Process command must contain non-empty string arguments")
    argv = list(command)
    if any(not isinstance(part, str) or not part for part in argv):
        raise ValueError("Process command must contain non-empty string arguments")
    kwargs = {
        "stdout": subprocess.PIPE if capture_output else None,
        "stderr": subprocess.PIPE if capture_output else None,
        "text": text,
        "shell": False,
        "cwd": cwd,
        "env": dict(env) if env is not None else None,
    }
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        kwargs["start_new_session"] = True

    process = subprocess.Popen(argv, **kwargs)
    if cancel_event is None:
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            _terminate_process_tree(process)
            stdout, stderr = _drain_after_termination(process)
            raise subprocess.TimeoutExpired(
                argv, timeout,
                output=stdout if stdout is not None else exc.output,
                stderr=stderr if stderr is not None else exc.stderr,
            ) from exc
    else:
        deadline = time.monotonic() + timeout
        while True:
            if cancel_event.is_set():
                _terminate_process_tree(process)
                _drain_after_termination(process)
                raise ProcessCancelled("Process cancelled by worker control plane")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                _terminate_process_tree(process)
                stdout, stderr = _drain_after_termination(process)
                raise subprocess.TimeoutExpired(argv, timeout, output=stdout, stderr=stderr)
            try:
                stdout, stderr = process.communicate(timeout=min(0.2, remaining))
                break
            except subprocess.TimeoutExpired:
                continue

    return subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)
