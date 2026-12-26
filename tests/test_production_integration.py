from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from cinematic_studio.renderers.compiler import compile_production
from cinematic_studio.renderers.production_runner import (
    build_svg_composite_layers, render_approved_production,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "tests/fixtures/production-valid-minimal.json").read_text(encoding="utf-8"))


class ProductionIntegrationTests(unittest.TestCase):
    def mixed_fixture(self):
        data = json.loads(json.dumps(FIXTURE))
        data["scenes"][0]["shots"][0]["visual_layers"] = ["blender_3d", "svg_2d"]
        data["approval"]["facts_approved"] = True
        data["approval"]["storyboard_approved"] = True
        return data

    def test_builds_transparent_svg_overlay_for_hybrid_shots(self):
        plan = compile_production(self.mixed_fixture())
        base, overlay = build_svg_composite_layers(plan)
        self.assertEqual(24, len(base))
        self.assertEqual(24, len(overlay))
        self.assertNotIn("<rect", base[0].svg_content)
        self.assertIn("Rp1.250.000", overlay[0].svg_content)
        self.assertNotIn("Rp1.250.000", base[0].svg_content)

    def test_integrates_mocked_renderers_and_writes_pending_acceptance_manifest(self):
        data = self.mixed_fixture()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            worker = Mock()
            def fake_blender_render(job, script, shot_dir):
                paths = []
                for n in range(job.frame_start, job.frame_end + 1):
                    frame = Path(shot_dir) / f"frame_{n:04d}.png"
                    frame.write_bytes(b"\x89PNG\r\n\x1a\n" + b"fake")
                    paths.append(str(frame))
                (Path(shot_dir) / "scene.blend").write_bytes(b"native-blend-project-fixture" * 100)
                return {"status": "success", "frames": paths}
            worker.render.side_effect = fake_blender_render

            svg = Mock()
            def fake_svg_render(frames, output_dir):
                output_dir = Path(output_dir)
                output_dir.mkdir(parents=True, exist_ok=True)
                for frame in frames:
                    (output_dir / f"frame_{frame.index:04d}.png").write_bytes(b"png")
                return {"status": "success", "frame_count": len(frames)}
            svg.render_sequence.side_effect = fake_svg_render

            pipeline = Mock()
            pipeline.compose_layers.side_effect = lambda *args, **kwargs: (
                Path(args[3]).write_bytes(b"fake-mp4") or {"status": "success", "frame_count": kwargs["frame_count"]}
            )
            # pathlib.write_bytes returns an integer, so return a structured result.
            def compose(*args, **kwargs):
                Path(args[3]).write_bytes(b"fake-mp4")
                return {"status": "success", "frame_count": kwargs["frame_count"]}
            pipeline.compose_layers.side_effect = compose

            report = render_approved_production(
                data, root / "frames", root / "final.mp4",
                blender_worker=worker, svg_renderer=svg, pipeline=pipeline,
            )
            self.assertEqual("success", report["status"])
            self.assertEqual(24, report["frame_count"])
            self.assertTrue(Path(report["render"]["blender"]["shots"][0]["blend_file"]).is_file())
            self.assertEqual("PENDING", report["human_visual_review"])
            self.assertEqual("NOT_APPROVED", report["release_approval"])
            self.assertTrue((root / "final.mp4").is_file())
            self.assertEqual(str(root / "final.mp4"), report["composite"]["output"])
            self.assertTrue(Path(report["manifest"]).is_file())




    def test_asset_scene_composer_is_bound_into_production_shot_pipeline(self):
        from unittest.mock import patch
        data = self.mixed_fixture()
        data["scenes"][0]["shots"][0]["visual_layers"] = ["blender_3d"]
        scene_json = {
            "project_id": data["project"]["id"],
            "frame_range": {"start": data["output"]["frame_start"], "end": data["output"]["frame_end"]},
            "frame_rate": {"numerator": data["output"]["fps_num"], "denominator": data["output"]["fps_den"]},
            "render_settings": {"resolution_x": data["output"]["width"], "resolution_y": data["output"]["height"]},
        }
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            shot_dir = root / "asset-shot"
            shot_dir.mkdir()
            frames = []
            for frame_no in range(data["output"]["frame_start"], data["output"]["frame_end"] + 1):
                path = shot_dir / f"frame_{frame_no:04d}.png"
                path.write_bytes(b"\x89PNG\r\n\x1a\nasset-frame")
                frames.append(str(path))
            blend = shot_dir / "scene.blend"
            blend.write_bytes(b"native-blend" * 200)
            worker = Mock()
            svg = Mock()
            def fake_svg(frames_in, output_dir):
                output_dir = Path(output_dir)
                output_dir.mkdir(parents=True, exist_ok=True)
                for frame in frames_in:
                    (output_dir / f"frame_{frame.index:04d}.png").write_bytes(b"png")
                return {"status": "success", "frame_count": len(frames_in)}
            svg.render_sequence.side_effect = fake_svg
            pipeline = Mock()
            def compose(*args, **kwargs):
                Path(args[3]).write_bytes(b"video")
                return {"status": "success", "frame_count": kwargs["frame_count"]}
            pipeline.compose_layers.side_effect = compose
            with (
                patch("cinematic_studio.renderers.asset_scene_composer.AssetSceneComposer.resolve_assets", return_value=[]),
                patch("cinematic_studio.renderers.asset_scene_composer.AssetSceneComposer.render",
                      return_value={"status": "success", "frames": frames, "blend_file": str(blend),
                                    "blend_sha256": "b" * 64}),
            ):
                report = render_approved_production(
                    data, root / "frames", root / "final.mp4",
                    blender_worker=worker, svg_renderer=svg, pipeline=pipeline,
                    project_root=root, asset_scenes={"shot-01": scene_json},
                )
            self.assertEqual("asset-and-procedural-blender", report["render"]["blender"]["backend"])
            self.assertEqual(24, report["render"]["blender"]["frame_count"])
            self.assertTrue((root / "frames" / "blender" / "frame_0000.png").is_file())
            self.assertEqual("asset-scene-composer", report["render"]["blender"]["shots"][0]["backend"])

    def test_asset_scene_binding_rejects_mismatched_frame_rate_before_render(self):
        data = self.mixed_fixture()
        data["scenes"][0]["shots"][0]["visual_layers"] = ["blender_3d"]
        scene_json = {
            "project_id": data["project"]["id"],
            "frame_range": {"start": 0, "end": 23},
            "frame_rate": {"numerator": 30, "denominator": 1},
            "render_settings": {"resolution_x": data["output"]["width"], "resolution_y": data["output"]["height"]},
        }
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError, "frame rate"):
                render_approved_production(
                    data, Path(td) / "frames", Path(td) / "out.mp4",
                    blender_worker=Mock(), svg_renderer=Mock(), pipeline=Mock(),
                    project_root=Path(td), asset_scenes={"shot-01": scene_json},
                )

    def test_muxes_reviewed_wav_only_after_manifest_audio_approval(self):
        data = self.mixed_fixture()
        data["audio"] = {
            "narration": [], "music_beds": [], "sound_effects": [],
            "mix": {"sample_rate": 48000, "channels": 2,
                    "loudness_target_lufs": -16, "true_peak_limit_dbtp": -1}
        }
        data["approval"]["audio_approved"] = True
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            audio = root / "reviewed.wav"
            audio.write_bytes(b"reviewed-audio")
            worker = Mock()
            def fake_blender_render(job, script, shot_dir):
                paths = []
                for n in range(job.frame_start, job.frame_end + 1):
                    frame = Path(shot_dir) / f"frame_{n:04d}.png"
                    frame.write_bytes(b"\x89PNG\r\n\x1a\n" + b"fake")
                    paths.append(str(frame))
                (Path(shot_dir) / "scene.blend").write_bytes(b"native-blend-project-fixture" * 100)
                return {"status": "success", "frames": paths}
            worker.render.side_effect = fake_blender_render
            svg = Mock()
            def fake_svg_render(frames, output_dir):
                output_dir = Path(output_dir)
                output_dir.mkdir(parents=True, exist_ok=True)
                for frame in frames:
                    (output_dir / f"frame_{frame.index:04d}.png").write_bytes(b"png")
                return {"status": "success", "frame_count": len(frames)}
            svg.render_sequence.side_effect = fake_svg_render
            pipeline = Mock()
            def compose(*args, **kwargs):
                Path(args[3]).write_bytes(b"video-only")
                return {"status": "success", "frame_count": kwargs["frame_count"]}
            pipeline.compose_layers.side_effect = compose
            pipeline.mux_audio.return_value = {"status": "success", "output": str(root / "final.mp4")}
            report = render_approved_production(
                data, root / "frames", root / "final.mp4",
                blender_worker=worker, svg_renderer=svg, pipeline=pipeline, audio_path=audio,
            )
            pipeline.mux_audio.assert_called_once()
            self.assertEqual("APPROVED_PER_MANIFEST", report["human_audio_review"])
            self.assertEqual("success", report["audio"]["status"])

    def test_audio_render_preflight_requires_reviewed_wav_before_render(self):
        data = self.mixed_fixture()
        data["audio"] = {
            "narration": [], "music_beds": [], "sound_effects": [],
            "mix": {"sample_rate": 48000, "channels": 2,
                    "loudness_target_lufs": -16, "true_peak_limit_dbtp": -1}
        }
        data["approval"]["audio_approved"] = True
        with tempfile.TemporaryDirectory() as td:
            svg = Mock()
            with self.assertRaisesRegex(ValueError, "provide --audio"):
                render_approved_production(
                    data, Path(td) / "frames", Path(td) / "out.mp4",
                    svg_renderer=svg, pipeline=Mock(), blender_worker=Mock(),
                )
            svg.render_sequence.assert_not_called()

    def test_audio_file_without_manifest_audio_section_is_rejected_before_render(self):
        data = self.mixed_fixture()
        with tempfile.TemporaryDirectory() as td:
            audio = Path(td) / "voice.wav"
            audio.write_bytes(b"wav")
            svg = Mock()
            with self.assertRaisesRegex(ValueError, "no audio section"):
                render_approved_production(
                    data, Path(td) / "frames", Path(td) / "out.mp4",
                    svg_renderer=svg, pipeline=Mock(), blender_worker=Mock(),
                    audio_path=audio,
                )
            svg.render_sequence.assert_not_called()

    def test_audio_metadata_requires_explicit_audio_file(self):
        data = self.mixed_fixture()
        data["audio"] = {
            "narration": [], "music_beds": [], "sound_effects": [],
            "mix": {"sample_rate": 48000, "channels": 2,
                    "loudness_target_lufs": -16, "true_peak_limit_dbtp": -1}
        }
        data["approval"]["audio_approved"] = True
        plan = compile_production(data)
        self.assertTrue(plan.approval["audio_approved"])


if __name__ == "__main__":
    unittest.main()
