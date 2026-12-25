from __future__ import annotations

import tomllib
import unittest
from pathlib import Path


class InstallMetadataTests(unittest.TestCase):
    def test_editable_install_metadata_declares_cli_and_runtime_dependencies(self):
        root = Path(__file__).resolve().parents[1]
        metadata = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual("cinematic-json-blender-studio", metadata["project"]["name"])
        self.assertGreaterEqual(metadata["project"]["requires-python"], ">=3.13")
        self.assertIn("cinematic-studio", metadata["project"]["scripts"])
        self.assertIn("cinematic-studio-gui", metadata["project"]["scripts"])
        self.assertIn("jsonschema==4.26.0", metadata["project"]["dependencies"])
        self.assertIn("Pillow==12.3.0", metadata["project"]["dependencies"])


if __name__ == "__main__":
    unittest.main()
