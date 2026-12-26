from __future__ import annotations

import base64
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from cinematic_studio.renderers.blender_adapter import (
    BlenderAdapterError, build_blender_scene_script, render_blender_shots,
)
from cinematic_studio.renderers.compiler import compile_production
from cinematic_studio.style.profiles import list_profiles

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "tests/fixtures/production-valid-minimal.json").read_text(encoding="utf-8"))


class BlenderAdapterTests(unittest.TestCase):
    def approved_blender(self):
        data = json.loads(json.dumps(FIXTURE))
        data["scenes"][0]["shots"][0]["visual_layers"] = ["blender_3d"]
        data["approval"]["facts_approved"] = True
        data["approval"]["storyboard_approved"] = True
        return data

    def test_script_contains_fixed_code_and_base64_inert_payload(self):
        config = {
            "output_dir": "C:/safe/output",
            "width": 1920, "height": 1080, "fps_num": 24, "fps_den": 1,
            "frame_start": 0, "frame_end": 23, "engine": "BLENDER_EEVEE",
            "samples": 32, "palette": ["#ffffff", "#101827", "#22a6b3", "#f5a623", "#2ecc71"],
            "title": "Title; __import__('os').system('bad')",
            "facts": ["Rp1.250.000"],
            "style_id": "hybrid_data_storytelling",
            "materials": ["principled_bsdf", "emission", "glass"],
            "lighting": "balanced_soft_key_fill",
            "camera_grammar": "static_3d_with_2d_overlay",
            "motion_principles": ["ease_in_out", "data_driven_motion", "secondary_motion"],
        }
        script = build_blender_scene_script(config)
        encoded = script.split('CFG = json.loads(base64.b64decode("', 1)[1].split('"', 1)[0]
        payload = json.loads(base64.b64decode(encoded).decode("utf-8"))
        self.assertEqual(config, payload)
        self.assertIn("bpy.ops.render.render(animation=True)", script)
        self.assertIn("bpy.ops.wm.save_as_mainfile", script)
        self.assertNotIn("Title; __import__", script)


    def test_all_registered_profiles_have_deterministic_blender_scene_mappings(self):
        for profile in list_profiles():
            config = {
                "output_dir": "render-output",
                "width": 640, "height": 360, "fps_num": 24, "fps_den": 1,
                "frame_start": 0, "frame_end": 2,
                "engine": profile["blender_engine"], "samples": profile["blender_samples"],
                "palette": profile["palette"], "title": profile["name"], "facts": [],
                "style_id": profile["id"], "materials": profile["materials"],
                "lighting": profile["lighting"], "camera_grammar": profile["camera_grammar"],
                "motion_principles": profile["motion_principles"],
            }
            script = build_blender_scene_script(config)
            encoded = script.split('CFG = json.loads(base64.b64decode("', 1)[1].split('"', 1)[0]
            payload = json.loads(base64.b64decode(encoded).decode("utf-8"))
            self.assertEqual(profile["id"], payload["style_id"])

    def test_rejects_invalid_engine_and_palette(self):
        config = {
            "output_dir": "x", "width": 1920, "height": 1080, "fps_num": 24,
            "fps_den": 1, "frame_start": 0, "frame_end": 1,
            "engine": "arbitrary", "samples": 8, "palette": ["#000000", "#ffffff"],
            "title": "x", "facts": [],
        }
        with self.assertRaises(BlenderAdapterError):
            build_blender_scene_script(config)

    def test_renders_and_stitches_blender_shot_frames_using_worker_contract(self):
        plan = compile_production(self.approved_blender())
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            worker = Mock()
            def fake_render(job, script, shot_dir):
                paths = []
                for n in range(job.frame_start, job.frame_end + 1):
                    path = Path(shot_dir) / f"frame_{n:04d}.png"
                    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"test")
                    paths.append(str(path))
                (Path(shot_dir) / "scene.blend").write_bytes(b"native-blend-project-fixture" * 100)
                return {"status": "success", "frames": paths}
            worker.render.side_effect = fake_render
            result = render_blender_shots(plan, root, worker=worker)
            self.assertEqual(24, result["frame_count"])
            self.assertTrue((root / "frame_0000.png").is_file())
            self.assertTrue((root / "frame_0023.png").is_file())
            self.assertEqual(1, worker.render.call_count)
            self.assertTrue(Path(result["shots"][0]["blend_file"]).is_file())
            self.assertEqual(64, len(result["shots"][0]["blend_sha256"]))

    def test_renders_mixed_shots_as_blender_base_layer(self):
        data = self.approved_blender()
        data["scenes"][0]["shots"][0]["visual_layers"] = ["blender_3d", "svg_2d"]
        plan = compile_production(data)
        with tempfile.TemporaryDirectory() as td:
            worker = Mock()
            def fake_render(job, script, shot_dir):
                paths = []
                for n in range(job.frame_start, job.frame_end + 1):
                    path = Path(shot_dir) / f"frame_{n:04d}.png"
                    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"test")
                    paths.append(str(path))
                (Path(shot_dir) / "scene.blend").write_bytes(b"native-blend-project-fixture" * 100)
                return {"status": "success", "frames": paths}
            worker.render.side_effect = fake_render
            result = render_blender_shots(plan, Path(td), worker=worker)
            self.assertEqual(24, result["frame_count"])
            self.assertEqual("blender-layer", result["backend"])
            self.assertTrue(Path(result["shots"][0]["blend_file"]).is_file())


if __name__ == "__main__":
    unittest.main()
