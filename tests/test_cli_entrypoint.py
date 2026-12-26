from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from cinematic_studio.cli.main import cmd_nemotron_probe


class CLIEntrypointTests(unittest.TestCase):

    def test_nemotron_probe_writes_secret_free_capability_report(self):
        class FakeProvider:
            def __init__(self, config):
                self.config = config
            def probe(self):
                return {"provider_id": "nvidia_nim", "model_id": self.config.model_id,
                        "available": True, "model_count": 1}
            def probe_capabilities(self):
                return {"provider_id": "nvidia_nim", "model_id": self.config.model_id,
                        "available": True, "structured_output": True,
                        "tool_calling": True, "vision": False}

        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "nim-probe.json"
            args = Namespace(endpoint="https://integrate.api.nvidia.com/v1",
                              model="nvidia/test-nemotron",
                              credential_ref="env:NVIDIA_NIM_API_KEY", output=str(output))
            stdout = io.StringIO()
            with patch("cinematic_studio.cli.main.NemotronProvider", FakeProvider), contextlib.redirect_stdout(stdout):
                result = cmd_nemotron_probe(args)
            self.assertEqual(0, result)
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual("available", report["status"])
            self.assertFalse(report["project_context_uploaded"])
            self.assertNotIn("api_key", output.read_text(encoding="utf-8").casefold())
            self.assertIn("nvidia/test-nemotron", stdout.getvalue())

    def test_module_help_loads_and_lists_production_render_command(self):
        result = subprocess.run(
            [sys.executable, "-m", "cinematic_studio", "--help"],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("render-production-svg", result.stdout)
        self.assertIn("render-production-blender", result.stdout)
        self.assertIn("render-production", result.stdout)
        self.assertIn("compile-production", result.stdout)
        self.assertIn("run-production", result.stdout)
        self.assertIn("nemotron-probe", result.stdout)


if __name__ == "__main__":
    unittest.main()
