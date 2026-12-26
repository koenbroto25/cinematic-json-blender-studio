"""Portable real-Blender integration smoke for asset import, editable saves and reopen.

Run with: python tests/feasibility/blender_native_smoke.py
Requires Blender on PATH (or BLENDER_PATH) and the project test dependencies.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from cinematic_studio.assets.catalog import AssetCatalog
from cinematic_studio.qa.render_quality import RenderQualityAssurance
from cinematic_studio.renderers.asset_scene_composer import AssetSceneComposer
from cinematic_studio.renderers.blender_worker import BlenderWorker


OBJ = """# Original procedural smoke fixture; generated for this test only.
o SmokeEnvironment
v -2 -2 0
v 2 -2 0
v 2 2 0
v -2 2 0
v -2 -2 0.2
v 2 -2 0.2
v 2 2 0.2
v -2 2 0.2
f 1 2 3 4
f 5 8 7 6
f 1 5 6 2
f 2 6 7 3
f 3 7 8 4
f 5 1 4 8
"""


def main() -> None:
    blender_path = os.environ.get("BLENDER_PATH") or shutil.which("blender")
    if not blender_path:
        raise SystemExit("Blender executable not found; set BLENDER_PATH or add blender to PATH")

    with tempfile.TemporaryDirectory(prefix="cinematic-blender-native-") as temp:
        root = Path(temp)
        project = root / "project"
        project.mkdir()
        source = root / "source"
        source.mkdir()
        obj_path = source / "environment.obj"
        obj_path.write_text(OBJ, encoding="utf-8")
        digest = hashlib.sha256(obj_path.read_bytes()).hexdigest()

        catalog = AssetCatalog(project, "blender-native-smoke")
        metadata = {
            "asset_id": "smoke-environment",
            "version": "1.0.0",
            "category": "environment",
            "title": "Original Blender Smoke Environment",
            "source_url": "https://example.invalid/cinematic-studio-smoke-fixture",
            "license": {
                "status": "verified",
                "identifier": "CC0-1.0",
                "url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "evidence_ref": "original-test-fixture",
                "attribution_text": None,
            },
            "files": [{
                "filename": "environment.obj",
                "format": "obj",
                "size_bytes": obj_path.stat().st_size,
                "sha256": digest,
            }],
            "blender_compatibility": {
                "minimum_version": "3.0",
                "maximum_version": None,
                "tested_versions": [],
            },
            "dependencies": [],
            "tags": ["smoke", "environment", "original"],
            "installed_status": "catalogued",
        }
        catalog.add(metadata)
        catalog.stage_install("smoke-environment", "1.0.0", source,
                              owner_approved=True, approval_id="ci-stage")
        catalog.install_staged("smoke-environment", "1.0.0",
                               owner_approved=True, approval_id="ci-install")
        manifest = json.loads((project / "manifests" / "project_assets.json").read_text(encoding="utf-8"))
        asset_hash = manifest["assets"][0]["sha256"]

        worker = BlenderWorker(blender_path, max_retries=0)
        detected = worker.detect()
        generator = Path(__file__).resolve().parents[2] / "cinematic_studio" / "assets" / "starter_library" / "rigged_humanoid_generator.py"
        rigged_dir = root / "rigged"
        rigged_dir.mkdir()
        rigged_file = rigged_dir / "starter-rigged-humanoid.blend"
        rigged_report_file = root / "rigged-character-report.json"
        rigged_process = subprocess.run(
            [blender_path, "--background", "--disable-autoexec", "--python", str(generator),
             "--", str(rigged_file), str(rigged_report_file)],
            capture_output=True, text=True, timeout=300, check=False,
        )
        if rigged_process.returncode != 0 or not rigged_file.is_file() or not rigged_report_file.is_file():
            raise RuntimeError("Rigged humanoid generator failed:\\n" + rigged_process.stdout + "\\n" + rigged_process.stderr)
        rigged_report = json.loads(rigged_report_file.read_text(encoding="utf-8"))
        assert rigged_report["status"] == "PASS"
        assert rigged_report["bone_count"] >= 12
        assert rigged_report["animation_action"] == "StarterHumanoid_WalkCycle"
        assert set(rigged_report["bone_names"]) >= set(rigged_report["vertex_groups"])
        assert len(rigged_report["vertex_groups"]) >= 12
        rigged_hash = hashlib.sha256(rigged_file.read_bytes()).hexdigest()
        rigged_metadata = {
            "asset_id": "starter-rigged-humanoid",
            "version": "1.0.0",
            "category": "character",
            "title": "Rigged Humanoid Starter",
            "creator": "Cinematic JSON Blender Studio project contributors",
            "source_url": "https://github.com/koenbroto25/cinematic-json-blender-studio/blob/main/cinematic_studio/assets/starter_library/rigged_humanoid_generator.py",
            "license": {
                "status": "verified", "identifier": "CC0-1.0",
                "url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "evidence_ref": "starter_library/LICENSE.md",
                "attribution_text": "No attribution required; CC0 1.0.",
            },
            "files": [{
                "filename": rigged_file.name, "format": "blend",
                "size_bytes": rigged_file.stat().st_size, "sha256": rigged_hash,
            }],
            "blender_compatibility": {"minimum_version": "3.0", "maximum_version": None, "tested_versions": []},
            "dependencies": [], "tags": ["starter", "character", "rigged", "walk-cycle", "humanoid"],
            "installed_status": "catalogued",
        }
        catalog.add(rigged_metadata)
        catalog.stage_install("starter-rigged-humanoid", "1.0.0", rigged_dir,
                              owner_approved=True, approval_id="rigged-stage")
        catalog.install_staged("starter-rigged-humanoid", "1.0.0",
                               owner_approved=True, approval_id="rigged-install")
        manifest = json.loads((project / "manifests" / "project_assets.json").read_text(encoding="utf-8"))
        rigged_asset_hash = next(item["sha256"] for item in manifest["assets"]
                                 if item["asset_id"] == "starter-rigged-humanoid")
        scene = {
            "scene_version": "1.0.0",
            "scene_id": "blender-native-smoke",
            "project_id": "blender-native-smoke",
            "blender_version": detected["version"],
            "frame_rate": {"numerator": 24, "denominator": 1},
            "frame_range": {"start": 1, "end": 2},
            "asset_bindings": [
                {
                    "asset_id": "smoke-environment",
                    "version": "1.0.0",
                    "sha256": asset_hash,
                    "role": "environment",
                },
                {
                    "asset_id": "starter-rigged-humanoid",
                    "version": "1.0.0",
                    "sha256": rigged_asset_hash,
                    "role": "character",
                },
            ],
            "objects": [
                {
                    "object_id": "environment",
                    "kind": "asset",
                    "asset_id": "smoke-environment",
                    "transform": {"location": [0, 0, 0], "rotation": [0, 0, 0], "scale": [1, 1, 1]},
                },
                {
                    "object_id": "character",
                    "kind": "asset",
                    "asset_id": "starter-rigged-humanoid",
                    "transform": {"location": [2, 0, 0], "rotation": [0, 0, 0], "scale": [0.8, 0.8, 0.8]},
                },
                {
                    "object_id": "hero",
                    "kind": "primitive",
                    "primitive": "cube",
                    "transform": {"location": [0, 0, 1], "rotation": [0, 0, 0], "scale": [0.5, 0.5, 0.5]},
                },
                {
                    "object_id": "camera-1",
                    "kind": "camera",
                    "transform": {"location": [7, -10, 6], "rotation": [0, 0, 0], "scale": [1, 1, 1]},
                },
            ],
            "animations": [{
                "animation_id": "hero-rotation",
                "target_object_id": "hero",
                "action_id": "rotate_z",
                "start_frame": 1,
                "end_frame": 2,
            }],
            "camera": {"object_id": "camera-1", "movement": "static", "target_object_id": "hero"},
            "lights": [{"object_id": "key-light", "light_type": "area", "intensity": 900}],
            "render_settings": {
                "engine": os.environ.get("BLENDER_SMOKE_ENGINE", "BLENDER_EEVEE_NEXT"),
                "resolution_x": 320,
                "resolution_y": 180,
                "fps": 24,
                "samples": 8,
            },
        }
        output = root / "render"
        result = AssetSceneComposer(project).render(scene, output, worker=worker)
        blend_file = Path(result["blend_file"])
        assert blend_file.is_file() and blend_file.stat().st_size > 1024
        frames = sorted(output.glob("frame_*.png"))
        assert len(frames) == 2, f"expected two rendered frames, got {len(frames)}"
        for frame in frames:
            with Image.open(frame) as image:
                image.verify()
            with Image.open(frame) as image:
                assert image.size == (320, 180), f"unexpected dimensions: {image.size}"

        reopen_report = root / "reopened.json"
        verify_script = (
            "import bpy, json; "
            "assert bpy.data.objects.get('hero') is not None; "
            "assert bpy.data.objects.get('camera-1') is not None; "
            f"open({json.dumps(str(reopen_report))}, 'w', encoding='utf-8').write(json.dumps({{"
            "'scene_id': bpy.context.scene.get('cinematic_scene_id'), "
            "'project_id': bpy.context.scene.get('cinematic_project_id'), "
            "'asset_ids': bpy.context.scene.get('cinematic_asset_ids'), "
            "'rigged_action': next((obj.animation_data.action.name for obj in bpy.data.objects "
            "if obj.type == 'ARMATURE' and obj.get('cinematic_object_id') == 'character' "
            "and obj.animation_data and obj.animation_data.action), None), "
            "'rigged_bone_count': next((len(obj.data.bones) for obj in bpy.data.objects "
            "if obj.type == 'ARMATURE' and obj.get('cinematic_object_id') == 'character'), 0), "
            "'objects': sorted(obj.name for obj in bpy.data.objects)}))"
        )
        reopened = subprocess.run(
            [blender_path, "--background", str(blend_file), "--python-expr", verify_script],
            capture_output=True, text=True, timeout=300, check=False,
        )
        if reopened.returncode != 0 or not reopen_report.is_file():
            raise RuntimeError(
                "Saved .blend could not be reopened and inspected:\\n"
                + reopened.stdout + "\\n" + reopened.stderr
            )
        reopened_data = json.loads(reopen_report.read_text(encoding="utf-8"))
        assert reopened_data["scene_id"] == "blender-native-smoke"
        assert reopened_data["project_id"] == "blender-native-smoke"
        assert "smoke-environment" in reopened_data["asset_ids"]
        assert "starter-rigged-humanoid" in reopened_data["asset_ids"]
        assert reopened_data["rigged_action"] == "StarterHumanoid_WalkCycle"
        assert reopened_data["rigged_bone_count"] >= 12

        qa = RenderQualityAssurance()
        report = qa.inspect_frames(frames, expected_count=2, expected_dimensions=(320, 180),
                                   contact_sheet=output / "contact-sheet.png")
        assert report["status"] == "review_required", json.dumps(report)
        assert (output / "contact-sheet.png").is_file()
        # Full production acceptance: approved Production JSON -> real Blender EEVEE
        # shot -> editable .blend -> SVG overlays -> FFmpeg MP4 -> ffprobe validation.
        from cinematic_studio.renderers.production_runner import render_approved_production
        from cinematic_studio.ffmpeg import FFmpegPipeline

        production = json.loads(
            (Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "production-valid-minimal.json")
            .read_text(encoding="utf-8")
        )
        production["output"]["width"] = 320
        production["output"]["height"] = 180
        production["output"]["frame_end"] = 1
        production["scenes"][0]["frame_end"] = 1
        production["scenes"][0]["shots"][0]["frame_end"] = 1
        production_e2e_dir = root / "production-e2e"
        production_video = production_e2e_dir / "final.mp4"
        ffmpeg_pipeline = FFmpegPipeline()
        production_report = render_approved_production(
            production, production_e2e_dir / "frames", production_video,
            blender_worker=worker, pipeline=ffmpeg_pipeline,
        )
        assert production_report["status"] == "success"
        assert production_report["frame_count"] == 2
        assert production_video.is_file() and production_video.stat().st_size > 1024
        blender_shots = production_report["render"]["blender"]["shots"]
        assert len(blender_shots) == 1
        production_blend = Path(blender_shots[0]["blend_file"])
        assert production_blend.is_file() and production_blend.stat().st_size > 1024
        video_validation = ffmpeg_pipeline.validate_output(
            production_video, expected_width=320, expected_height=180,
            expected_fps_num=24, expected_fps_den=1, expected_frames=2,
        )
        assert video_validation["valid"], json.dumps(video_validation)
        reopened_production = subprocess.run(
            [blender_path, "--background", str(production_blend), "--python-expr",
             "import bpy; assert bpy.data.objects.get('Procedural Hero') is not None; assert bpy.context.scene.camera is not None"],
            capture_output=True, text=True, timeout=300, check=False,
        )
        if reopened_production.returncode != 0:
            raise RuntimeError("Production .blend could not be reopened: " + reopened_production.stdout + reopened_production.stderr)

        # Exercise the full Production JSON -> mapped installed asset -> Blender
        # AssetSceneComposer -> MP4 path, not just the composer in isolation.
        asset_production = json.loads(json.dumps(production))
        asset_production["project"]["id"] = "blender-native-smoke"
        asset_scene = json.loads(json.dumps(scene))
        asset_scene["frame_range"] = {"start": 0, "end": 1}
        asset_scene["render_settings"].update({
            "resolution_x": 320, "resolution_y": 180,
            "engine": os.environ.get("BLENDER_SMOKE_ENGINE", "BLENDER_EEVEE_NEXT"),
            "samples": 8,
        })
        for animation in asset_scene["animations"]:
            animation["start_frame"] = 0
            animation["end_frame"] = 1
        asset_production_dir = root / "asset-production-e2e"
        asset_production_video = asset_production_dir / "asset-driven.mp4"
        asset_production_report = render_approved_production(
            asset_production, asset_production_dir / "frames", asset_production_video,
            blender_worker=worker, pipeline=FFmpegPipeline(),
            project_root=project, asset_scenes={"shot-01": asset_scene},
        )
        assert asset_production_report["status"] == "success"
        assert asset_production_report["frame_count"] == 2
        assert asset_production_video.is_file() and asset_production_video.stat().st_size > 1024
        asset_shots = asset_production_report["render"]["blender"]["shots"]
        assert len(asset_shots) == 1, json.dumps(asset_shots)
        asset_shot = asset_shots[0]
        assert asset_shot["backend"] == "asset-scene-composer", json.dumps(asset_shot)
        asset_ids = {item["asset_id"] for item in asset_shot["assets"]}
        assert asset_ids == {"smoke-environment", "starter-rigged-humanoid"}, json.dumps(asset_shot)
        asset_blend = Path(asset_shot["blend_file"])
        assert asset_blend.is_file() and asset_blend.stat().st_size > 1024
        asset_video_validation = FFmpegPipeline().validate_output(
            asset_production_video, expected_width=320, expected_height=180,
            expected_fps_num=24, expected_fps_den=1, expected_frames=2,
        )
        assert asset_video_validation["valid"], json.dumps(asset_video_validation)
        asset_reopen_report = root / "asset-production-reopened.json"
        asset_verify_script = (
            "import bpy, json; "
            "scene=bpy.context.scene; "
            "assert scene.get('cinematic_project_id') == 'blender-native-smoke'; "
            "assert scene.get('cinematic_scene_id') == 'blender-native-smoke-asset-scene'; "
            "ids=json.loads(scene.get('cinematic_asset_ids')); "
            "assert set(ids) == {'smoke-environment','starter-rigged-humanoid'}; "
            "assert any(obj.get('cinematic_object_id') == 'environment' for obj in bpy.data.objects); "
            "assert any(obj.get('cinematic_object_id') == 'character' for obj in bpy.data.objects); "
            f"open({json.dumps(str(asset_reopen_report))}, 'w', encoding='utf-8').write(json.dumps({{"
            "'project_id': scene.get('cinematic_project_id'), "
            "'scene_id': scene.get('cinematic_scene_id'), "
            "'asset_ids': ids, "
            "'objects': sorted(obj.name for obj in bpy.data.objects)}))"
        )
        asset_reopened = subprocess.run(
            [blender_path, "--background", str(asset_blend), "--python-expr", asset_verify_script],
            capture_output=True, text=True, timeout=300, check=False,
        )
        if asset_reopened.returncode != 0 or not asset_reopen_report.is_file():
            raise RuntimeError(
                "Asset-driven Production .blend could not be reopened and inspected:\\n"
                + asset_reopened.stdout + "\\n" + asset_reopened.stderr
            )
        asset_reopened_data = json.loads(asset_reopen_report.read_text(encoding="utf-8"))
        assert asset_reopened_data["project_id"] == "blender-native-smoke"
        assert set(asset_reopened_data["asset_ids"]) == asset_ids

        evidence = {
            "status": "PASS",
            "production_json_to_mp4": "PASS",
            "production_mp4_sha256": hashlib.sha256(production_video.read_bytes()).hexdigest(),
            "production_blend_sha256": hashlib.sha256(production_blend.read_bytes()).hexdigest(),
            "production_blend_reopen": "PASS",
            "production_video_validation": video_validation,
            "asset_driven_production_json_to_mp4": "PASS",
            "asset_driven_production_mp4_sha256": hashlib.sha256(asset_production_video.read_bytes()).hexdigest(),
            "asset_driven_blend_sha256": hashlib.sha256(asset_blend.read_bytes()).hexdigest(),
            "asset_driven_blend_reopen": "PASS",
            "asset_driven_asset_ids": sorted(asset_ids),
            "asset_driven_video_validation": asset_video_validation,
            "blender": detected,
            "render_engine": os.environ.get("BLENDER_SMOKE_ENGINE", "BLENDER_EEVEE_NEXT"),
            "asset_import": "PASS",
            "rigged_character_generator": "PASS",
            "rigged_character_bones": rigged_report["bone_count"],
            "rigged_character_action": rigged_report["animation_action"],
            "rigged_character_imported_into_scene": "PASS",
            "rigged_character_blend": "starter-rigged-humanoid.blend",
            "editable_blend_saved": "scene.blend",
            "blend_sha256": hashlib.sha256(blend_file.read_bytes()).hexdigest(),
            "reopen_and_inspect": "PASS",
            "frame_count": len(frames),
            "contact_sheet": "contact-sheet.png",
            "technical_qa": report["status"],
            "human_visual_review_required": True,
        }
        artifact_dir = os.environ.get("BLENDER_SMOKE_ARTIFACT_DIR")
        if artifact_dir:
            destination = Path(artifact_dir).resolve()
            destination.mkdir(parents=True, exist_ok=True)
            for item in output.iterdir():
                if item.is_file():
                    shutil.copy2(item, destination / item.name)
            shutil.copy2(rigged_file, destination / rigged_file.name)
            shutil.copy2(rigged_report_file, destination / "rigged-character-report.json")
            shutil.copytree(production_e2e_dir, destination / "production-e2e", dirs_exist_ok=True)
            shutil.copytree(asset_production_dir, destination / "asset-production-e2e", dirs_exist_ok=True)
            shutil.copy2(asset_reopen_report, destination / "asset-production-reopened.json")
            (destination / "report.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
