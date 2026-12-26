"""Trusted declarative Blender adapter for approved RenderPlan shots.

Only an internal, fixed Blender script is executed. Production JSON values are
passed as base64-encoded data and are never interpreted as Python source.
"""
from __future__ import annotations

import base64
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any
from threading import Event

from cinematic_studio.renderers.blender_worker import BlenderJob, BlenderWorker
from cinematic_studio.renderers.compiler import RenderPlan, compile_production
from cinematic_studio.style.profiles import get_profile
from cinematic_studio.ffmpeg import ExportSpec, FFmpegPipeline


class BlenderAdapterError(ValueError):
    pass


_BLENDER_TEMPLATE = r'''
import base64
import json
import math
import os
import bpy

CFG = json.loads(base64.b64decode("__PAYLOAD_B64__").decode("utf-8"))
scene = bpy.context.scene
requested_engine = CFG["engine"]
available_engines = {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
engine_aliases = {"BLENDER_EEVEE": "BLENDER_EEVEE_NEXT", "BLENDER_EEVEE_NEXT": "BLENDER_EEVEE"}
if requested_engine not in available_engines:
    requested_engine = engine_aliases.get(requested_engine, requested_engine)
if requested_engine not in available_engines:
    raise RuntimeError("Requested Blender render engine is unavailable: " + CFG["engine"])
scene.render.engine = requested_engine
scene.render.resolution_x = CFG["width"]
scene.render.resolution_y = CFG["height"]
scene.render.resolution_percentage = 100
scene.render.fps = CFG["fps_num"]
scene.render.fps_base = CFG["fps_den"]
scene.frame_start = CFG["frame_start"]
scene.frame_end = CFG["frame_end"]
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "8"
scene.render.film_transparent = False
scene.render.filepath = os.path.join(CFG["output_dir"], "frame_")
scene.render.use_file_extension = True
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
if CFG["engine"] == "CYCLES":
    scene.cycles.device = "CPU"
    scene.cycles.samples = CFG["samples"]
    scene.cycles.max_bounces = 4

def rgb(hex_value):
    value = hex_value.lstrip("#")
    return tuple(int(value[i:i+2], 16) / 255.0 for i in (0, 2, 4)) + (1.0,)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.color = rgb(CFG["palette"][0])[:3]

# Ground plane and a procedural hero object; all content comes from the
# validated declarative plan, never from imported scripts.
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -1.2))
floor = bpy.context.object
floor.name = "Studio Ground"
floor_mat = bpy.data.materials.new("Studio Ground Material")
floor_mat.diffuse_color = rgb(CFG["palette"][0])
floor.data.materials.append(floor_mat)

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.35, location=(0, 0, 0))
hero = bpy.context.object
hero.name = "Procedural Hero"
hero_mat = bpy.data.materials.new("Studio Hero Material")
hero_mat.diffuse_color = rgb(CFG["palette"][1])
hero_mat.use_nodes = True
hero_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgb(CFG["palette"][1])
hero_mat.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.18
hero_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.32
hero.data.materials.append(hero_mat)
hero.rotation_euler = (0, 0, 0)
hero.keyframe_insert(data_path="rotation_euler", frame=CFG["frame_start"])
hero.rotation_euler = (0, 0, math.radians(360))
hero.keyframe_insert(data_path="rotation_euler", frame=CFG["frame_end"])

# Exact approved labels are rendered as text geometry.
label = CFG["title"]
if CFG["facts"]:
    label += "\n" + " | ".join(CFG["facts"])
bpy.ops.object.text_add(location=(-3.4, -1.4, 0.15), rotation=(math.radians(90), 0, 0))
text_obj = bpy.context.object
text_obj.name = "Approved Production Labels"
text_obj.data.body = label
text_obj.data.align_x = "CENTER"
text_obj.data.size = 0.38
text_obj.data.extrude = 0.002
text_mat = bpy.data.materials.new("Approved Text Material")
text_mat.diffuse_color = rgb(CFG["palette"][2] if len(CFG["palette"]) > 2 else CFG["palette"][1])
text_obj.data.materials.append(text_mat)

camera_data = bpy.data.cameras.new("Production Camera")
camera = bpy.data.objects.new("Production Camera", camera_data)
bpy.context.collection.objects.link(camera)
camera.location = (5.4, -8.5, 4.2)
direction = -camera.location
camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
camera_data.lens = 50
scene.camera = camera

key_data = bpy.data.lights.new("Key Light", type="AREA")
key_data.energy = 1800
key_data.shape = "DISK"
key_data.size = 6
key = bpy.data.objects.new("Key Light", key_data)
bpy.context.collection.objects.link(key)
key.location = (1, -4, 7)

fill_data = bpy.data.lights.new("Fill Light", type="AREA")
fill_data.energy = 700
fill_data.size = 5
fill = bpy.data.objects.new("Fill Light", fill_data)
bpy.context.collection.objects.link(fill)
fill.location = (-5, -1, 3)

scene.render.image_settings.file_format = "PNG"
scene.frame_set(CFG["frame_start"])
bpy.ops.render.render(animation=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CFG["output_dir"], "scene.blend"))
'''


def build_blender_scene_script(config: dict[str, Any]) -> str:
    """Return a fixed trusted script with JSON values encoded as inert data."""
    required = {
        "output_dir", "width", "height", "fps_num", "fps_den",
        "frame_start", "frame_end", "engine", "samples", "palette",
        "title", "facts", "style_id", "materials", "lighting",
        "camera_grammar", "motion_principles",
    }
    if set(config) != required:
        raise BlenderAdapterError("Blender adapter config fields are incomplete or unexpected")
    if config["engine"] not in {"BLENDER_EEVEE", "CYCLES"}:
        raise BlenderAdapterError("Unsupported Blender engine")
    try:
        registered_profile = get_profile(config["style_id"])
    except (KeyError, TypeError) as exc:
        raise BlenderAdapterError("Unknown style profile") from exc
    if (
        config["materials"] != registered_profile.materials
        or config["lighting"] != registered_profile.lighting
        or config["camera_grammar"] != registered_profile.camera_grammar
        or config["motion_principles"] != registered_profile.motion_principles
    ):
        raise BlenderAdapterError("Blender style directives must match the registered style profile")
    if not isinstance(config["samples"], int) or config["samples"] < 1:
        raise BlenderAdapterError("Blender samples must be a positive integer")
    if not (16 <= int(config["width"]) <= 16384 and 16 <= int(config["height"]) <= 16384):
        raise BlenderAdapterError("Invalid Blender render dimensions")
    if int(config["fps_num"]) < 1 or int(config["fps_den"]) < 1:
        raise BlenderAdapterError("Invalid Blender frame rate")
    if int(config["frame_start"]) < 0 or int(config["frame_end"]) < int(config["frame_start"]):
        raise BlenderAdapterError("Invalid Blender frame range")
    if not isinstance(config["palette"], list) or len(config["palette"]) < 2:
        raise BlenderAdapterError("At least two style palette colors are required")
    for color in config["palette"]:
        if not isinstance(color, str) or len(color) != 7 or not color.startswith("#"):
            raise BlenderAdapterError("Style palette contains an invalid color")
        try:
            int(color[1:], 16)
        except ValueError as exc:
            raise BlenderAdapterError("Style palette contains an invalid color") from exc
    if not isinstance(config["facts"], list) or not all(isinstance(x, str) for x in config["facts"]):
        raise BlenderAdapterError("Fact labels must be an array of exact strings")
    encoded = base64.b64encode(
        json.dumps(config, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).decode("ascii")
    return _BLENDER_TEMPLATE.replace("__PAYLOAD_B64__", encoded)


def render_blender_shots(
    plan: RenderPlan,
    output_dir: Path,
    *,
    worker: BlenderWorker | None = None,
    cancel_event: Event | None = None,
) -> dict[str, Any]:
    """Render Blender-only shots to a contiguous, verified PNG sequence."""
    if not plan.approval.get("facts_approved") or not plan.approval.get("storyboard_approved"):
        raise BlenderAdapterError("Render plan is missing required human approvals")
    width, height = int(plan.output["width"]), int(plan.output["height"])
    fps_num, fps_den = int(plan.output["fps_num"]), int(plan.output["fps_den"])
    first, last = int(plan.output["frame_start"]), int(plan.output["frame_end"])
    profile = get_profile(plan.style_id)
    engine = profile.blender_engine
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.glob("frame_*.png")):
        raise BlenderAdapterError("Blender frame output directory already contains frames; choose a fresh directory")
    worker = worker or BlenderWorker()
    occupied: set[int] = set()
    rendered_shots: list[dict[str, Any]] = []

    for scene in plan.scenes:
        for shot in scene.shots:
            allowed_backends = {"blender", "svg"}
            if not set(shot.backends).issubset(allowed_backends):
                raise BlenderAdapterError(
                    f"Shot {shot.id} requires unsupported layers {shot.backends}"
                )
            start, end = max(first, shot.frame_start), min(last, shot.frame_end)
            if end < start or "blender" not in shot.backends:
                continue
            expected = set(range(start, end + 1))
            overlap = occupied.intersection(expected)
            if overlap:
                raise BlenderAdapterError(f"Overlapping shot frames: {sorted(overlap)}")
            shot_key = hashlib.sha256(f"{scene.id}:{shot.id}".encode()).hexdigest()[:12]
            shot_dir = output_dir / f"shot-{shot_key}"
            shot_dir.mkdir(parents=True, exist_ok=True)
            config = {
                "output_dir": str(shot_dir),
                "width": width, "height": height,
                "fps_num": fps_num, "fps_den": fps_den,
                "frame_start": start, "frame_end": end,
                "engine": engine, "samples": profile.blender_samples,
                "palette": list(plan.palette),
                "title": plan.project_title,
                "facts": list(shot.fact_labels),
                "style_id": profile.id,
                "materials": list(profile.materials),
                "lighting": profile.lighting,
                "camera_grammar": profile.camera_grammar,
                "motion_principles": list(profile.motion_principles),
            }
            script = build_blender_scene_script(config)
            job = BlenderJob(
                engine=engine, resolution_x=width, resolution_y=height,
                fps=fps_num, fps_base=fps_den, frame_start=start, frame_end=end,
                output_dir=shot_dir, samples=profile.blender_samples, device="CPU",
            )
            result = worker.render(job, script, shot_dir, **({"cancel_event": cancel_event} if cancel_event is not None else {}))
            frame_paths = [Path(item) for item in result.get("frames", [])]
            frame_paths = sorted(frame_paths)
            blend_file = shot_dir / "scene.blend"
            if result.get("status") != "success" or len(frame_paths) != len(expected):
                raise BlenderAdapterError(
                    f"Blender shot {shot.id} returned {len(frame_paths)} frames; expected {len(expected)}"
                )
            if not blend_file.is_file() or blend_file.stat().st_size < 1024:
                raise BlenderAdapterError(f"Blender shot {shot.id} did not save a valid native .blend project")
            for frame_no, frame_path in zip(sorted(expected), frame_paths):
                if not frame_path.is_file() or not frame_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
                    raise BlenderAdapterError(f"Blender frame is missing or invalid: {frame_path}")
                target = output_dir / f"frame_{frame_no:04d}.png"
                if target.exists():
                    raise BlenderAdapterError(f"Duplicate output frame: {target.name}")
                shutil.copy2(frame_path, target)
            occupied.update(expected)
            rendered_shots.append({
                "scene_id": scene.id, "shot_id": shot.id,
                "frame_start": start, "frame_end": end,
                "frame_count": len(frame_paths), "engine": engine,
                "output_dir": str(shot_dir), "blend_file": str(blend_file),
                "blend_sha256": hashlib.sha256(blend_file.read_bytes()).hexdigest(),
            })

    required: set[int] = set()
    for scene in plan.scenes:
        for shot in scene.shots:
            if "blender" in shot.backends:
                required.update(range(max(first, shot.frame_start), min(last, shot.frame_end) + 1))
    if occupied != required:
        raise BlenderAdapterError(f"Blender timeline coverage mismatch; missing={sorted(required - occupied)[:8]}")
    return {
        "status": "success", "backend": "blender-layer",
        "frame_count": len(required), "frames_dir": str(output_dir),
        "shots": rendered_shots, "engine": engine, "device": "CPU",
    }


def render_approved_blender_production(
    production: dict[str, Any],
    frames_dir: Path,
    output_video: Path,
    *,
    worker: BlenderWorker | None = None,
    pipeline: FFmpegPipeline | None = None,
) -> dict[str, Any]:
    """Compile approved JSON, render Blender-only shots and encode an MP4."""
    plan = compile_production(production, require_approval=True)
    render_result = render_blender_shots(plan, frames_dir, worker=worker)
    pipeline = pipeline or FFmpegPipeline()
    pipeline.detect()
    spec = ExportSpec(
        width=int(plan.output["width"]), height=int(plan.output["height"]),
        fps_num=int(plan.output["fps_num"]), fps_den=int(plan.output["fps_den"]),
    )
    video_result = pipeline.encode_sequence(
        str(Path(frames_dir) / "frame_%04d.png"), Path(output_video), spec,
        start_frame=int(plan.output["frame_start"]),
    )
    report = {
        "status": "success", "backend": "blender-only",
        "project_id": plan.project_id, "source_hash": plan.source_hash,
        "render": render_result, "video": video_result,
        "audio_status": "NOT_MUXED", "human_visual_review": "PENDING",
        "release_approval": "NOT_APPROVED",
    }
    manifest = Path(output_video).with_suffix(".render-manifest.json")
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    report["manifest"] = str(manifest)
    return report
