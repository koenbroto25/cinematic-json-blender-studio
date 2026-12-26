"""Generate an original, CC0 rigged humanoid starter asset inside Blender.

Invocation:
  blender --background --disable-autoexec --python rigged_humanoid_generator.py -- OUTPUT.blend REPORT.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def main() -> None:
    try:
        separator = sys.argv.index("--")
        output_path = Path(sys.argv[separator + 1]).resolve()
        report_path = Path(sys.argv[separator + 2]).resolve()
    except (ValueError, IndexError) as exc:
        raise SystemExit("Expected output .blend and report .json paths after --") from exc

    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 24
    scene.render.fps = 24

    armature_data = bpy.data.armatures.new("StarterHumanoidRig")
    rig = bpy.data.objects.new("StarterHumanoidRig", armature_data)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")

    bone_specs = [
        ("root", (0, 0, 0.02), (0, 0, 0.48), None),
        ("spine", (0, 0, 0.48), (0, 0, 1.34), "root"),
        ("neck", (0, 0, 1.34), (0, 0, 1.54), "spine"),
        ("head", (0, 0, 1.54), (0, 0, 1.96), "neck"),
        ("upper_arm.L", (0, 0, 1.25), (-0.43, 0, 1.20), "spine"),
        ("forearm.L", (-0.43, 0, 1.20), (-0.76, 0, 0.98), "upper_arm.L"),
        ("hand.L", (-0.76, 0, 0.98), (-0.92, 0, 0.95), "forearm.L"),
        ("upper_arm.R", (0, 0, 1.25), (0.43, 0, 1.20), "spine"),
        ("forearm.R", (0.43, 0, 1.20), (0.76, 0, 0.98), "upper_arm.R"),
        ("hand.R", (0.76, 0, 0.98), (0.92, 0, 0.95), "forearm.R"),
        ("thigh.L", (0.14, 0, 0.48), (0.14, 0, 0.08), "root"),
        ("shin.L", (0.14, 0, 0.08), (0.14, 0, -0.31), "thigh.L"),
        ("foot.L", (0.14, 0, -0.31), (0.14, -0.25, -0.31), "shin.L"),
        ("thigh.R", (-0.14, 0, 0.48), (-0.14, 0, 0.08), "root"),
        ("shin.R", (-0.14, 0, 0.08), (-0.14, 0, -0.31), "thigh.R"),
        ("foot.R", (-0.14, 0, -0.31), (-0.14, -0.25, -0.31), "shin.R"),
    ]
    edit_bones = {}
    for name, head, tail, parent_name in bone_specs:
        bone = armature_data.edit_bones.new(name)
        bone.head = head
        bone.tail = tail
        edit_bones[name] = bone
    for name, head, tail, parent_name in bone_specs:
        if parent_name:
            edit_bones[name].parent = edit_bones[parent_name]
            edit_bones[name].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front = True
    rig["cinematic_asset_id"] = "starter-rigged-humanoid"
    rig["cinematic_rig_profile"] = "simple_humanoid_v1"
    rig["cinematic_license"] = "CC0-1.0"

    parts = [
        ("torso", "spine", (0, 0, 0.95), (0.25, 0.16, 0.40)),
        ("pelvis", "root", (0, 0, 0.52), (0.23, 0.15, 0.16)),
        ("neck", "neck", (0, 0, 1.44), (0.08, 0.08, 0.13)),
        ("head", "head", (0, 0, 1.73), (0.17, 0.16, 0.22)),
        ("upper_arm_L", "upper_arm.L", (-0.22, 0, 1.21), (0.25, 0.10, 0.10)),
        ("forearm_L", "forearm.L", (-0.60, 0, 1.09), (0.20, 0.09, 0.09)),
        ("hand_L", "hand.L", (-0.86, 0, 0.97), (0.10, 0.07, 0.07)),
        ("upper_arm_R", "upper_arm.R", (0.22, 0, 1.21), (0.25, 0.10, 0.10)),
        ("forearm_R", "forearm.R", (0.60, 0, 1.09), (0.20, 0.09, 0.09)),
        ("hand_R", "hand.R", (0.86, 0, 0.97), (0.10, 0.07, 0.07)),
        ("thigh_L", "thigh.L", (0.14, 0, 0.28), (0.11, 0.12, 0.25)),
        ("shin_L", "shin.L", (0.14, 0, -0.12), (0.09, 0.10, 0.23)),
        ("foot_L", "foot.L", (0.14, -0.08, -0.34), (0.10, 0.18, 0.07)),
        ("thigh_R", "thigh.R", (-0.14, 0, 0.28), (0.11, 0.12, 0.25)),
        ("shin_R", "shin.R", (-0.14, 0, -0.12), (0.09, 0.10, 0.23)),
        ("foot_R", "foot.R", (-0.14, -0.08, -0.34), (0.10, 0.18, 0.07)),
    ]
    mesh_parts = []
    for name, bone_name, location, scale in parts:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=location)
        obj = bpy.context.object
        obj.name = name
        obj.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        group = obj.vertex_groups.new(name=bone_name)
        group.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        mesh_parts.append(obj)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in mesh_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_parts[0]
    bpy.ops.object.join()
    mesh = bpy.context.object
    mesh.name = "StarterHumanoidMesh"
    mesh.parent = rig
    armature_modifier = mesh.modifiers.new("StarterHumanoidDeform", "ARMATURE")
    armature_modifier.object = rig
    mesh["cinematic_rigged_mesh"] = True

    material = bpy.data.materials.new("StarterHumanoidMatte")
    material.diffuse_color = (0.22, 0.42, 0.72, 1.0)
    mesh.data.materials.append(material)

    rig.animation_data_create()
    for frame, swing in ((1, -0.35), (12, 0.35), (24, -0.35)):
        scene.frame_set(frame)
        for bone_name, angle in (
            ("upper_arm.L", swing * 0.65), ("upper_arm.R", -swing * 0.65),
            ("thigh.L", -swing), ("thigh.R", swing),
            ("shin.L", max(0.0, swing) * 0.7), ("shin.R", max(0.0, -swing) * 0.7),
        ):
            pose_bone = rig.pose.bones[bone_name]
            pose_bone.rotation_mode = "XYZ"
            pose_bone.rotation_euler.x = angle
            pose_bone.keyframe_insert(data_path="rotation_euler", frame=frame, group=bone_name)
    if rig.animation_data and rig.animation_data.action:
        rig.animation_data.action.name = "StarterHumanoid_WalkCycle"

    bpy.ops.object.camera_add(location=(3.5, -6.5, 2.2))
    camera = bpy.context.object
    camera.name = "StarterHumanoidCamera"
    camera.rotation_euler = (Vector((0, 0, 0.8)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    bpy.ops.object.light_add(type="AREA", location=(1.5, -3.5, 4.0))
    key_light = bpy.context.object
    key_light.data.energy = 650
    key_light.data.shape = "DISK"
    key_light.data.size = 4.0

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))
    report = {
        "status": "PASS",
        "asset_id": "starter-rigged-humanoid",
        "rig_object": rig.name,
        "mesh_object": mesh.name,
        "bone_count": len(armature_data.bones),
        "bone_names": sorted(bone.name for bone in armature_data.bones),
        "animation_action": rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None,
        "frame_range": [scene.frame_start, scene.frame_end],
        "vertex_groups": sorted(group.name for group in mesh.vertex_groups),
        "packed_external_data": True,
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
