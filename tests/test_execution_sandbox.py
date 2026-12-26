from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from cinematic_studio.core.sandbox import SandboxUnavailable, build_sandbox_command


class SandboxPolicyTests(unittest.TestCase):
    def test_missing_bubblewrap_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("cinematic_studio.core.sandbox.shutil.which", side_effect=lambda name: None):
                with self.assertRaises(SandboxUnavailable):
                    build_sandbox_command([sys.executable, "-c", "pass"], Path(directory))

    def test_windows_is_explicitly_unsupported(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("cinematic_studio.core.sandbox.sys.platform", "win32"):
                with self.assertRaises(SandboxUnavailable):
                    build_sandbox_command([sys.executable, "-c", "pass"], Path(directory))

    def test_command_enforces_read_only_root_network_and_workspace_mounts(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("cinematic_studio.core.sandbox.shutil.which", side_effect=lambda name: f"/usr/bin/{name}" if name in {"bwrap", "prlimit"} else None):
                command = build_sandbox_command([sys.executable, "-c", "pass"], Path(directory))
        self.assertIn("--unshare-net", command)
        self.assertIn("--ro-bind", command)
        self.assertIn("--bind", command)
        self.assertIn("/tmp/workspace", command)
        self.assertNotIn("--share-net", command)
        # CPU, output size, open files, process count and address space are
        # capped by inherited Linux rlimits, not just by caller-side timeout.
        self.assertIn("/usr/bin/prlimit", command)
        for limit in ("--cpu=120:120", "--fsize=1073741824:1073741824",
                      "--nofile=256:256", "--nproc=64:64",
                      "--as=4294967296:4294967296"):
            self.assertIn(limit, command)

    def test_missing_prlimit_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("cinematic_studio.core.sandbox.shutil.which",
                       side_effect=lambda name: "/usr/bin/bwrap" if name == "bwrap" else None):
                with self.assertRaises(SandboxUnavailable):
                    build_sandbox_command([sys.executable, "-c", "pass"], Path(directory))

    def test_unresolvable_workspace_fails_closed(self):
        with patch("cinematic_studio.core.sandbox.shutil.which", return_value="/usr/bin/bwrap"):
            with self.assertRaises(SandboxUnavailable):
                build_sandbox_command([sys.executable, "-c", "pass"], Path("/definitely/not/a/real/workspace"))


@unittest.skipUnless(sys.platform.startswith("linux") and shutil.which("bwrap"),
                     "Requires Linux Bubblewrap for real OS enforcement")
class BubblewrapIntegrationTests(unittest.TestCase):
    def test_workspace_write_allowed_host_write_denied_and_network_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            host_pid = os.getpid()
            script = f"""
from pathlib import Path
import os
import socket
import resource
expected = dict(zip((resource.RLIMIT_CPU, resource.RLIMIT_FSIZE, resource.RLIMIT_NOFILE, resource.RLIMIT_NPROC, resource.RLIMIT_AS), (120, 1073741824, 256, 64, 4294967296)))
for key, limit in expected.items():
    soft, hard = resource.getrlimit(key)
    if soft != limit or hard != limit:
        raise SystemExit('resource limit not enforced: ' + str(key) + '=' + str(soft) + ',' + str(hard))
if os.getpid() == {host_pid}:
    raise SystemExit(f'PID namespace not isolated: pid={{os.getpid()}}')
if Path('/home/runner').exists():
    raise SystemExit('host runner home is visible inside sandbox')
Path('/tmp/workspace/allowed.txt').write_text('sandbox-ok', encoding='utf-8')
try:
    Path('/etc/cinematic-sandbox-denied').write_text('no', encoding='utf-8')
except OSError:
    pass
else:
    raise SystemExit('write outside workspace unexpectedly succeeded')
sock = socket.socket()
sock.settimeout(1)
try:
    sock.connect(('1.1.1.1', 53))
except OSError:
    pass
else:
    raise SystemExit('network unexpectedly available')
finally:
    sock.close()
"""
            command = build_sandbox_command([sys.executable, "-c", script], workspace)
            result = subprocess.run(command, capture_output=True, text=True, timeout=15, check=False)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual("sandbox-ok", (workspace / "allowed.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
