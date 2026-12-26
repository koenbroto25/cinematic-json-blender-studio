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
        evidence = {
            "status": "PASS",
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
            (destination / "report.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
