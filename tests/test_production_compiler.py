from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from cinematic_studio.renderers.compiler import CompileError, compile_production

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "tests/fixtures/production-valid-minimal.json").read_text(encoding="utf-8"))


class ProductionCompilerTests(unittest.TestCase):
    def approved(self):
        data = copy.deepcopy(FIXTURE)
        data["approval"]["facts_approved"] = True
        data["approval"]["storyboard_approved"] = True
        return data

    def test_compiles_valid_approved_production_deterministically(self):
        data = self.approved()
        first = compile_production(data).to_dict()
        second = compile_production(data).to_dict()
        self.assertEqual(first, second)
        self.assertEqual(data["project"]["id"], first["project_id"])
        self.assertEqual(64, len(first["source_hash"]))
        self.assertTrue(first["scenes"])

    def test_unapproved_storyboard_is_blocked(self):
        data = self.approved()
        data["approval"]["storyboard_approved"] = False
        with self.assertRaisesRegex(CompileError, "storyboard_approved"):
            compile_production(data)

    def test_audio_requires_its_own_approval(self):
        data = self.approved()
        data["audio"] = {
            "narration": [], "music_beds": [], "sound_effects": [],
            "mix": {"sample_rate": 48000, "channels": 2,
                    "loudness_target_lufs": -16, "true_peak_limit_dbtp": -1}
        }
        with self.assertRaisesRegex(CompileError, "audio_approved"):
            compile_production(data)

    def test_invalid_manifest_is_rejected(self):
        data = self.approved()
        data["unexpected_code"] = "import os"
        with self.assertRaisesRegex(CompileError, "invalid"):
            compile_production(data)

    def test_shot_without_renderable_layer_is_rejected(self):
        data = self.approved()
        data["scenes"][0]["shots"][0]["visual_layers"] = []
        with self.assertRaisesRegex(CompileError, "no renderable visual layer"):
            compile_production(data)


if __name__ == "__main__":
    unittest.main()
