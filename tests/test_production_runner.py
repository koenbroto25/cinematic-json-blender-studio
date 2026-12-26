from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from cinematic_studio.renderers.compiler import compile_production
from cinematic_studio.renderers.production_runner import (
    ProductionRenderError, build_svg_frames, _render_production_blender_layers,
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

    def test_asset_scene_mapping_routes_production_shot_through_asset_composer(self):
        plan = compile_production(self._approved_fixture())
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project_root = root / "project"
            project_root.mkdir()
            asset_file = project_root / "environment.obj"
            asset_file.write_bytes(b"verified smoke asset bytes")
            output_dir = root / "blender-output"
            scene_mapping = {
                "project_id": plan.project_id,
                "scene_id": "scene-asset-01",
                "frame_range": {"start": 0, "end": 23},
                "frame_rate": {"numerator": 24, "denominator": 1},
                "render_settings": {"resolution_x": 1920, "resolution_y": 1080},
            }
            composer = Mock()
            composer.resolve_assets.return_value = [
                {"asset_id": "environment-01", "path": str(asset_file), "format": "obj"}
            ]

            def render(_scene, shot_dir, **_kwargs):
                shot_dir.mkdir(parents=True, exist_ok=True)
                frames = []
                for frame_no in range(24):
                    frame = shot_dir / f"frame_{frame_no:04d}.png"
                    frame.write_bytes(b"\\x89PNG\\r\\n\\x1a\\nframe")
                    frames.append(str(frame))
                blend_file = shot_dir / "scene.blend"
                blend_file.write_bytes(b"native blend fixture" * 100)
                return {
                    "status": "success", "frames": frames,
                    "blend_file": str(blend_file), "blend_sha256": hashlib.sha256(blend_file.read_bytes()).hexdigest(),
                }

            composer.render.side_effect = render
            with patch("cinematic_studio.renderers.asset_scene_composer.AssetSceneComposer", return_value=composer):
                report = _render_production_blender_layers(
                    plan, output_dir, project_root=project_root,
                    asset_scenes={"shot-01": scene_mapping},
                )

            self.assertEqual("asset-and-procedural-blender", report["backend"])
            self.assertEqual(24, report["frame_count"])
            self.assertEqual("asset-scene-composer", report["shots"][0]["backend"])
            self.assertEqual("environment-01", report["shots"][0]["assets"][0]["asset_id"])
            self.assertEqual(hashlib.sha256(asset_file.read_bytes()).hexdigest(),
                             report["shots"][0]["assets"][0]["sha256"])
            self.assertEqual(24, len(list(output_dir.glob("frame_*.png"))))
            composer.resolve_assets.assert_called_once_with(scene_mapping)
            composer.render.assert_called_once()

    def test_asset_scene_mapping_requires_project_root_and_exact_timeline(self):
        plan = compile_production(self._approved_fixture())
        mapping = {
            "project_id": plan.project_id,
            "frame_range": {"start": 1, "end": 23},
            "frame_rate": {"numerator": 24, "denominator": 1},
            "render_settings": {"resolution_x": 1920, "resolution_y": 1080},
        }
        with self.assertRaisesRegex(ProductionRenderError, "require a project_root"):
            _render_production_blender_layers(plan, Path("unused"), asset_scenes={"shot-01": mapping})
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ProductionRenderError, "frame range"):
                _render_production_blender_layers(
                    plan, Path(temp) / "output", project_root=Path(temp),
                    asset_scenes={"shot-01": mapping},
                )

    def _approved_fixture(self):
        data = copy.deepcopy(FIXTURE)
        data["approval"]["facts_approved"] = True
        data["approval"]["storyboard_approved"] = True
        return data


if __name__ == "__main__":
    unittest.main()
