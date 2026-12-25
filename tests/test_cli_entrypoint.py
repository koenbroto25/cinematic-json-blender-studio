from __future__ import annotations

import subprocess
import sys
import unittest


class CLIEntrypointTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
