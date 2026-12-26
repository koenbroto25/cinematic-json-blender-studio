"""Windows-safe Blender native project save/reopen smoke (no GPU/render dependency)."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def main() -> None:
    blender_path = os.environ.get("BLENDER_PATH") or shutil.which("blender")
    if not blender_path:
        raise SystemExit("Blender executable not found; set BLENDER_PATH or add blender to PATH")

    with tempfile.TemporaryDirectory(prefix="cinematic-blender-windows-") as temp:
        root = Path(temp)
        blend_file = root / "windows-native-smoke.blend"
        report_file = root / "reopened.json"
        create_script = (
            "import bpy; "
            "bpy.ops.wm.read_factory_settings(use_empty=True); "
            "bpy.ops.mesh.primitive_cube_add(); "
            "obj = bpy.context.object; obj.name = 'starter-cube'; "
            "bpy.context.scene['cinematic_project_id'] = 'windows-runtime-smoke'; "
            "bpy.context.scene['cinematic_scene_id'] = 'windows-runtime-smoke'; "
            f"bpy.ops.wm.save_as_mainfile(filepath={json.dumps(str(blend_file))})"
        )
        created = subprocess.run(
            [blender_path, "--background", "--python-expr", create_script],
            capture_output=True, text=True, timeout=300, check=False,
        )
        if created.returncode != 0 or not blend_file.is_file() or blend_file.stat().st_size < 1024:
            raise RuntimeError("Windows Blender could not create a native project:\n" + created.stdout + "\n" + created.stderr)

        inspect_script = (
            "import bpy, json; "
            "assert bpy.data.objects.get('starter-cube') is not None; "
            f"open({json.dumps(str(report_file))}, 'w', encoding='utf-8').write(json.dumps({{"
            "'project_id': bpy.context.scene.get('cinematic_project_id'), "
            "'scene_id': bpy.context.scene.get('cinematic_scene_id'), "
            "'object_names': sorted(obj.name for obj in bpy.data.objects)}))"
        )
        reopened = subprocess.run(
            [blender_path, "--background", str(blend_file), "--python-expr", inspect_script],
            capture_output=True, text=True, timeout=300, check=False,
        )
        if reopened.returncode != 0 or not report_file.is_file():
            raise RuntimeError("Windows Blender could not reopen the native project:\n" + reopened.stdout + "\n" + reopened.stderr)
        report = json.loads(report_file.read_text(encoding="utf-8"))
        assert report["project_id"] == "windows-runtime-smoke"
        assert "starter-cube" in report["object_names"]

        generator = Path(__file__).resolve().parents[2] / "cinematic_studio" / "assets" / "starter_library" / "rigged_humanoid_generator.py"
        rigged_blend = root / "starter-rigged-humanoid.blend"
        rigged_report_file = root / "rigged-character.json"
        generated_rig = subprocess.run(
            [blender_path, "--background", "--disable-autoexec", "--python", str(generator),
             "--", str(rigged_blend), str(rigged_report_file)],
            capture_output=True, text=True, timeout=300, check=False,
        )
        if generated_rig.returncode != 0 or not rigged_blend.is_file() or not rigged_report_file.is_file():
            raise RuntimeError("Windows Blender rig generation failed:\\n" + generated_rig.stdout + "\\n" + generated_rig.stderr)
        rig_report = json.loads(rigged_report_file.read_text(encoding="utf-8"))
        assert rig_report["status"] == "PASS"
        assert rig_report["bone_count"] >= 12
        assert rig_report["animation_action"] == "StarterHumanoid_WalkCycle"
        assert set(rig_report["bone_names"]) >= set(rig_report["vertex_groups"])
        rig_reopen_report = root / "rigged-reopen.json"
        rig_inspect_script = (
            "import bpy, json; "
            "rig = bpy.data.objects.get('StarterHumanoidRig'); "
            "mesh = bpy.data.objects.get('StarterHumanoidMesh'); "
            "assert rig is not None and mesh is not None; "
            "assert rig.animation_data is not None and rig.animation_data.action is not None; "
            f"open({json.dumps(str(rig_reopen_report))}, 'w', encoding='utf-8').write(json.dumps({{"
            "'bone_count': len(rig.data.bones), "
            "'action': rig.animation_data.action.name, "
            "'vertex_group_count': len(mesh.vertex_groups)}}))"
        )
        rig_reopened = subprocess.run(
            [blender_path, "--background", str(rigged_blend), "--python-expr", rig_inspect_script],
            capture_output=True, text=True, timeout=300, check=False,
        )
        if rig_reopened.returncode != 0 or not rig_reopen_report.is_file():
            raise RuntimeError("Windows Blender could not reopen rigged asset:\\n" + rig_reopened.stdout + "\\n" + rig_reopened.stderr)
        rig_reopen_data = json.loads(rig_reopen_report.read_text(encoding="utf-8"))
        assert rig_reopen_data["bone_count"] >= 12
        assert rig_reopen_data["action"] == "StarterHumanoid_WalkCycle"
        assert rig_reopen_data["vertex_group_count"] >= 12

        evidence = {
            "status": "PASS",
            "blender_executable": str(blender_path),
            "native_project_saved": True,
            "native_project_reopened": True,
            "project_size_bytes": blend_file.stat().st_size,
            "project_sha256": hashlib.sha256(blend_file.read_bytes()).hexdigest(),
            "scene_metadata": report,
            "rigged_character": "PASS",
            "rigged_character_bones": rig_report["bone_count"],
            "rigged_character_action": rig_report["animation_action"],
            "rigged_character_reopen": "PASS",
            "rigged_character_sha256": hashlib.sha256(rigged_blend.read_bytes()).hexdigest(),
            "rendering": "not_run_headless_windows_runner_has_no_supported_render_device",
            "requires_local_eevee_acceptance": True,
        }
        artifact_dir = os.environ.get("BLENDER_SMOKE_ARTIFACT_DIR")
        if artifact_dir:
            destination = Path(artifact_dir).resolve()
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copy2(blend_file, destination / blend_file.name)
            shutil.copy2(rigged_blend, destination / rigged_blend.name)
            shutil.copy2(rigged_report_file, destination / "rigged-character.json")
            (destination / "report.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
