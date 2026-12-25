from __future__ import annotations

import copy
import json
import unittest
from dataclasses import replace
from pathlib import Path

from cinematic_studio.renderers.compiler import compile_production
from cinematic_studio.renderers.production_runner import (
    ProductionRenderError, build_svg_frames,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "tests/fixtures/production-valid-minimal.json").read_text(encoding="utf-8"))


class ProductionRunnerTests(unittest.TestCase):
    def svg_only_plan(self):
        data = copy.deepcopy(FIXTURE)
        data["scenes"][0]["shots"][0]["visual_layers"] = ["svg_2d"]
        data["approval"]["facts_approved"] = True
        data["approval"]["storyboard_approved"] = True
        return compile_production(data)

    def test_builds_contiguous_frames_with_exact_fact_labels(self):
        frames = build_svg_frames(self.svg_only_plan())
        self.assertEqual(24, len(frames))
        self.assertEqual(0, frames[0].index)
        self.assertEqual(23, frames[-1].index)
        self.assertIn("Rp1.250.000", frames[0].svg_content)

    def test_refuses_mixed_or_blender_shots_instead_of_dropping_layers(self):
        plan = compile_production(self._approved_fixture())
        with self.assertRaisesRegex(ProductionRenderError, "refuses mixed/3D"):
            build_svg_frames(plan)

    def test_refuses_uncovered_frames(self):
        plan = self.svg_only_plan()
        scene = plan.scenes[0]
        shot = scene.shots[0]
        shortened = replace(plan, scenes=(replace(scene, shots=(replace(shot, frame_end=20),)),))
        with self.assertRaisesRegex(ProductionRenderError, "uncovered frames"):
            build_svg_frames(shortened)

    def _approved_fixture(self):
        data = copy.deepcopy(FIXTURE)
        data["approval"]["facts_approved"] = True
        data["approval"]["storyboard_approved"] = True
        return data


if __name__ == "__main__":
    unittest.main()
