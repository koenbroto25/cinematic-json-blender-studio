"""Human approval gate tests for final rendering and export."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cinematic_studio.cli.main import _require_approved_production

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "production-valid-minimal.json"

class RenderApprovalGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "production.json"
        self.data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def tearDown(self):
        self.tmp.cleanup()

    def write(self):
        self.path.write_text(json.dumps(self.data), encoding="utf-8")

    def test_unapproved_facts_block_render(self):
        self.data["approval"]["facts_approved"] = False
        self.data["approval"]["storyboard_approved"] = True
        self.write()
        with self.assertRaisesRegex(ValueError, "facts_approved"):
            _require_approved_production(str(self.path))

    def test_unapproved_storyboard_blocks_render(self):
        self.data["approval"]["facts_approved"] = True
        self.data["approval"]["storyboard_approved"] = False
        self.write()
        with self.assertRaisesRegex(ValueError, "storyboard_approved"):
            _require_approved_production(str(self.path))

    def test_valid_human_approved_production_passes(self):
        self.data["approval"]["facts_approved"] = True
        self.data["approval"]["storyboard_approved"] = True
        self.write()
        result = _require_approved_production(str(self.path))
        self.assertEqual(result["project"]["id"], self.data["project"]["id"])

    def test_invalid_production_json_blocks_render(self):
        self.data["approval"]["facts_approved"] = True
        self.data["approval"]["storyboard_approved"] = True
        self.data["unexpected_executable"] = "print(1)"
        self.write()
        with self.assertRaisesRegex(ValueError, "Production JSON is invalid"):
            _require_approved_production(str(self.path))

    def test_audio_requires_separate_approval(self):
        self.data["approval"]["facts_approved"] = True
        self.data["approval"]["storyboard_approved"] = True
        self.data["audio"] = {"narration": [], "music_beds": [], "sound_effects": [], "mix": {"sample_rate": 48000, "channels": 2, "loudness_target_lufs": -16, "true_peak_limit_dbtp": -1}}
        self.write()
        with self.assertRaisesRegex(ValueError, "audio_approved"):
            _require_approved_production(str(self.path))

if __name__ == "__main__":
    unittest.main()
