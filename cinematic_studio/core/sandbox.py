"""Fail-closed Linux Bubblewrap boundary for agent-controlled execution.

The host filesystem is mounted read-only, the explicit task workspace is the
only writable host bind, temporary/home locations are private tmpfs mounts, and
network/PID namespaces are isolated. Windows is intentionally unsupported
until an AppContainer/restricted-token backend is verified.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Sequence


class SandboxUnavailable(RuntimeError):
    """Raised when the requested OS-enforced boundary cannot be established."""


def build_sandbox_command(command: Sequence[str], workspace: Path) -> list[str]:
    """Return a Bubblewrap command; never fall back to an ordinary subprocess."""
    if not sys.platform.startswith("linux") or not Path("/proc").exists():
        raise SandboxUnavailable("Required execution sandbox is not supported on this platform")
    executable = shutil.which("bwrap")
    if not executable:
        raise SandboxUnavailable("Bubblewrap is unavailable; refusing unsandboxed execution")
    if isinstance(command, (str, bytes)) or not command:
        raise ValueError("Sandbox command must be a non-empty argument sequence")
    argv = list(command)
    if any(not isinstance(part, str) or not part for part in argv):
        raise ValueError("Sandbox command arguments must be non-empty strings")
    try:
        root = Path(workspace).resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise SandboxUnavailable("Sandbox workspace could not be resolved safely") from exc
    if not root.is_dir():
        raise SandboxUnavailable("Sandbox workspace must be an existing directory")

    # Linux resource limits are inherited by every process started in the
    # namespace. These complement wall-clock supervision in ToolGateway.
    import resource
    resource_limits = [
        (resource.RLIMIT_CPU, 120, 120),
        (resource.RLIMIT_FSIZE, 1024 * 1024 * 1024, 1024 * 1024 * 1024),
        (resource.RLIMIT_NOFILE, 256, 256),
        (resource.RLIMIT_NPROC, 64, 64),
        (resource.RLIMIT_AS, 4 * 1024 * 1024 * 1024, 4 * 1024 * 1024 * 1024),
    ]

    # Root is visible read-only; sensitive home trees are replaced with private
    # tmpfs mounts. The task workspace is the sole writable host bind.
    return [
        executable,
        "--die-with-parent",
        "--new-session",
        *[part for limit in resource_limits for part in ("--rlimit", str(limit[0]), str(limit[1]), str(limit[2]))],
        "--unshare-user",
        "--unshare-pid",
        "--unshare-net",
        "--ro-bind", "/", "/",
        "--tmpfs", "/tmp",
        "--dir", "/tmp/workspace",
        "--bind", str(root), "/tmp/workspace",
        "--tmpfs", "/home",
        "--tmpfs", "/root",
        "--tmpfs", "/run",
        "--tmpfs", "/mnt",
        "--tmpfs", "/media",
        "--dir", "/tmp/home",
        "--setenv", "HOME", "/tmp/home",
        "--setenv", "TMPDIR", "/tmp",
        "--chdir", "/tmp/workspace",
        "--proc", "/proc",
        "--dev", "/dev",
        "--",
        *argv,
    ]
