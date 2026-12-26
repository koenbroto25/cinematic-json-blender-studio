"""Asset-driven declarative Blender Scene Composer.

Only fixed, trusted bpy operations are emitted. Scene JSON and local asset paths
are encoded as inert data; model-authored Python is never executed.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any

from cinematic_studio.ai.agent_contracts import AgentContractValidator
from cinematic_studio.renderers.blender_worker import BlenderJob, BlenderWorker


class AssetSceneError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_path(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or "\\" in relative or ":" in relative:
        raise AssetSceneError("Unsafe project asset path")
    path = PurePosixPath(relative)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise AssetSceneError("Unsafe project asset path")
    target = (root / Path(*path.parts)).resolve(strict=True)
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise AssetSceneError("Asset path escapes the project root") from exc
    return target


_ASSET_SCENE_TEMPLATE = r'''
import base64
import json
import math
import os
import bpy

# Imported .blend assets must not run embedded scripts or handlers.
bpy.context.preferences.filepaths.use_scripts_auto_execute = False

CFG = json.loads(base64.b64decode("__SCENE_B64__").decode("utf-8"))
SCENE = CFG["scene"]
scene = bpy.context.scene
requested_engine = SCENE["render_settings"]["engine"]
available_engines = {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
if requested_engine not in available_engines:
    engine_aliases = {"BLENDER_EEVEE_NEXT": "BLENDER_EEVEE", "BLENDER_EEVEE": "BLENDER_EEVEE_NEXT"}
    fallback_engine = engine_aliases.get(requested_engine)
    if fallback_engine not in available_engines:
        raise RuntimeError("Requested Blender render engine is unavailable: " + requested_engine)
    requested_engine = fallback_engine
scene.render.engine = requested_engine
scene.render.resolution_x = SCENE["render_settings"]["resolution_x"]
scene.render.resolution_y = SCENE["render_settings"]["resolution_y"]
scene.render.resolution_percentage = 100
scene.render.fps = SCENE["frame_rate"]["numerator"]
scene.render.fps_base = SCENE["frame_rate"]["denominator"]
scene.frame_start = SCENE["frame_range"]["start"]
scene.frame_end = SCENE["frame_range"]["end"]
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = os.path.join(__OUTPUT_DIR__, "frame_")
scene.render.use_file_extension = True
if scene.render.engine == "CYCLES":
    scene.cycles.device = "CPU"
    scene.cycles.samples = SCENE["render_settings"].get("samples", 32)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def apply_transform(obj, transform):
    obj.location = tuple(transform["location"])
    obj.rotation_euler = tuple(transform["rotation"])
    obj.scale = tuple(transform["scale"])

def import_asset(binding):
    path = binding["path"]
    fmt = binding["format"]
    before = set(bpy.data.objects)
    if fmt in ("glb", "gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif fmt == "fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif fmt == "obj":
        # Blender 3.x exposes the legacy importer; Blender 4.x uses wm.obj_import.
        if hasattr(bpy.ops.wm, "obj_import"):
            bpy.ops.wm.obj_import(filepath=path)
        elif hasattr(bpy.ops.import_scene, "obj"):
            bpy.ops.import_scene.obj(filepath=path)
        else:
            raise RuntimeError("OBJ importer is unavailable in this Blender build")
    elif fmt == "blend":
        with bpy.data.libraries.load(path, link=False) as (source, target):
            target.objects = list(source.objects)
            target.actions = list(source.actions)
        loaded_actions = [action for action in target.actions if action is not None]
        for obj in target.objects:
            if obj is not None:
                scene.collection.objects.link(obj)
                if obj.type == "ARMATURE" and loaded_actions:
                    obj.animation_data_create()
                    if obj.animation_data.action is None:
                        action = next((item for item in loaded_actions if "WalkCycle" in item.name), loaded_actions[0])
                        obj.animation_data.action = action
    else:
        raise RuntimeError("Unsupported Blender asset format: " + fmt)
    return [obj for obj in set(bpy.data.objects) - before if obj is not None]

asset_map = {item["asset_id"]: item for item in CFG["resolved_assets"]}
object_map = {}
for spec in SCENE["objects"]:
    kind = spec["kind"]
    if kind == "asset":
        binding = asset_map[spec["asset_id"]]
        imported = import_asset(binding)
        if not imported:
            raise RuntimeError("Asset importer produced no objects: " + spec["asset_id"])
        imported = [obj for obj in imported if obj]
        imported_set = set(imported)
        root_objects = [obj for obj in imported if obj.parent not in imported_set]
        for obj in root_objects:
            apply_transform(obj, spec["transform"])
        for index, obj in enumerate(imported, start=1):
            obj.name = spec["object_id"] if len(imported) == 1 else f"{spec['object_id']}_{index}"
            obj["cinematic_object_id"] = spec["object_id"]
        first_imported = next(iter(imported), None)
        if first_imported is None:
            raise RuntimeError("Asset importer returned no objects for " + spec["asset_id"])
        object_map[spec["object_id"]] = next(
            (obj for obj in imported if obj.type == "ARMATURE"), first_imported,
        )
    elif kind == "primitive":
        primitive = spec["primitive"]
        location = tuple(spec["transform"]["location"])
        if primitive == "cube": bpy.ops.mesh.primitive_cube_add(size=2, location=location)
        elif primitive == "sphere": bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=location)
        elif primitive == "cylinder": bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=2, location=location)
        elif primitive == "plane": bpy.ops.mesh.primitive_plane_add(size=2, location=location)
        elif primitive == "cone": bpy.ops.mesh.primitive_cone_add(radius1=1, depth=2, location=location)
        elif primitive == "torus": bpy.ops.mesh.primitive_torus_add(location=location)
        obj = bpy.context.object
        apply_transform(obj, spec["transform"])
        obj.name = spec["object_id"]
        obj["cinematic_object_id"] = spec["object_id"]
        object_map[spec["object_id"]] = obj
    elif kind == "text":
        bpy.ops.object.text_add()
        obj = bpy.context.object
        obj.data.body = spec.get("text", "")
        obj.data.size = 0.5
        apply_transform(obj, spec["transform"])
        obj.name = spec["object_id"]
        obj["cinematic_object_id"] = spec["object_id"]
        object_map[spec["object_id"]] = obj

for animation in SCENE["animations"]:
    obj = object_map[animation["target_object_id"]]
    start, end = animation["start_frame"], animation["end_frame"]
    action = animation["action_id"]
    obj.keyframe_insert(data_path="location", frame=start)
    obj.keyframe_insert(data_path="rotation_euler", frame=start)
    obj.keyframe_insert(data_path="scale", frame=start)
    if action == "rotate_z":
        obj.rotation_euler.z += math.tau
    elif action == "move_x":
        obj.location.x += float(animation.get("parameters", {}).get("distance", 2.0))
    elif action == "move_y":
        obj.location.y += float(animation.get("parameters", {}).get("distance", 2.0))
    elif action == "move_z" or action == "bounce":
        obj.location.z += float(animation.get("parameters", {}).get("distance", 1.0))
    elif action == "scale_pulse":
        obj.scale = tuple(value * 1.2 for value in obj.scale)
    else:
        raise RuntimeError("Unsupported declarative animation action: " + action)
    obj.keyframe_insert(data_path="location", frame=end)
    obj.keyframe_insert(data_path="rotation_euler", frame=end)
    obj.keyframe_insert(data_path="scale", frame=end)

camera_spec = SCENE["camera"]
camera_data = bpy.data.cameras.new("Cinematic Camera")
camera = bpy.data.objects.new(camera_spec["object_id"], camera_data)
scene.collection.objects.link(camera)
camera["cinematic_object_id"] = camera_spec["object_id"]
camera.location = (7, -10, 6)
target = object_map.get(camera_spec.get("target_object_id"))
if target:
    direction = target.location - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
else:
    camera.rotation_euler = (math.radians(65), 0, math.radians(35))
scene.camera = camera
if camera_spec["movement"] != "static":
    camera.keyframe_insert(data_path="location", frame=scene.frame_start)
    if camera_spec["movement"] in ("pan", "tracking"):
        camera.location.x += 1.0
    elif camera_spec["movement"] == "dolly":
        camera.location *= 0.85
    elif camera_spec["movement"] == "crane":
        camera.location.z += 1.0
    elif camera_spec["movement"] == "orbit":
        camera.rotation_euler.z += math.radians(12)
    elif camera_spec["movement"] == "tilt":
        camera.rotation_euler.x += math.radians(8)
    camera.keyframe_insert(data_path="location", frame=scene.frame_end)
    camera.keyframe_insert(data_path="rotation_euler", frame=scene.frame_end)

for light_spec in SCENE["lights"]:
    data = bpy.data.lights.new(light_spec["object_id"], type=light_spec["light_type"].upper())
    data.energy = light_spec["intensity"]
    light = bpy.data.objects.new(light_spec["object_id"], data)
    scene.collection.objects.link(light)
    light["cinematic_object_id"] = light_spec["object_id"]
    light.location = (4, -4, 6)

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.color = (0.025, 0.025, 0.025)
scene.frame_set(scene.frame_start)
# Store project provenance and pack external textures/images for offline reopen.
scene["cinematic_project_id"] = SCENE["project_id"]
scene["cinematic_scene_id"] = SCENE["scene_id"]
scene["cinematic_asset_ids"] = json.dumps(sorted(item["asset_id"] for item in CFG["resolved_assets"]))
bpy.ops.file.pack_all()
# Persist the editable native project before rendering the preview sequence.
blend_path = os.path.join(__OUTPUT_DIR__, "scene.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
bpy.ops.render.render(animation=True)
'''


class AssetSceneComposer:
    SUPPORTED_FORMATS = {"blend", "glb", "gltf", "fbx", "obj"}

    def __init__(self, project_root: Path, *, contracts: AgentContractValidator | None = None):
        self.root = Path(project_root).resolve()
        self.contracts = contracts or AgentContractValidator()
        self.manifest_path = self.root / "manifests" / "project_assets.json"
        self.catalog_path = self.root / "asset-catalog" / "catalog.json"

    def resolve_assets(self, scene: dict[str, Any]) -> list[dict[str, Any]]:
        validation = self.contracts.validate_scene(scene)
        if not validation["valid"]:
            raise AssetSceneError("Scene contract invalid: " + "; ".join(validation["errors"]))
        try:
            manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            catalog = json.loads(self.catalog_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise AssetSceneError("Project asset manifest or catalog is unavailable") from exc
        if manifest.get("project_id") != scene["project_id"]:
            raise AssetSceneError("Project asset manifest belongs to a different project")
        if not isinstance(manifest.get("assets"), list) or not isinstance(catalog.get("assets"), list):
            raise AssetSceneError("Project asset manifest or catalog has an invalid structure")
        resolved = []
        for binding in scene["asset_bindings"]:
            entry = next((item for item in manifest["assets"]
                          if item["asset_id"] == binding["asset_id"] and item["version"] == binding["version"]), None)
            metadata = next((item for item in catalog["assets"]
                             if item["asset_id"] == binding["asset_id"] and item["version"] == binding["version"]), None)
            if not entry or not metadata:
                raise AssetSceneError("Scene asset binding is not installed in this project")
            if entry["sha256"] != binding["sha256"] or entry["license_status"] not in {"verified", "user_supplied", "not_applicable"}:
                raise AssetSceneError("Scene asset hash or licence status does not match the project manifest")
            directory = _safe_path(self.root, entry["relative_path"])
            files = []
            for item in metadata["files"]:
                candidate = _safe_path(directory, item["filename"])
                if not candidate.is_file() or candidate.stat().st_size != item["size_bytes"] or _sha256(candidate) != item["sha256"]:
                    raise AssetSceneError("Installed asset failed file checksum verification")
                if item["format"] in self.SUPPORTED_FORMATS:
                    files.append({"path": str(candidate), "format": item["format"]})
            if not files:
                raise AssetSceneError("Asset has no supported Blender-importable file")
            resolved.append({"asset_id": binding["asset_id"], **files[0]})
        return resolved

    def build_script(self, scene: dict[str, Any]) -> str:
        resolved = self.resolve_assets(scene)
        payload = {"scene": scene, "resolved_assets": resolved}
        encoded = base64.b64encode(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")).decode("ascii")
        return _ASSET_SCENE_TEMPLATE.replace("__SCENE_B64__", encoded)

    def render(self, scene: dict[str, Any], output_dir: Path, *,
               worker: BlenderWorker | None = None,
               cancel_event: Any = None) -> dict[str, Any]:
        script = self.build_script(scene)
        settings = scene["render_settings"]
        frame_range = scene["frame_range"]
        rate = scene["frame_rate"]
        output_dir = Path(output_dir).resolve()
        job = BlenderJob(
            engine=settings["engine"], resolution_x=settings["resolution_x"],
            resolution_y=settings["resolution_y"], fps=rate["numerator"],
            fps_base=rate["denominator"], frame_start=frame_range["start"],
            frame_end=frame_range["end"], output_dir=output_dir,
            samples=settings.get("samples", 32), device="CPU",
        )
        result = (worker or BlenderWorker()).render(
            job, script, output_dir,
            **({"cancel_event": cancel_event} if cancel_event is not None else {}),
        )
        if result.get("status") != "success" or result.get("frame_count") != frame_range["end"] - frame_range["start"] + 1:
            raise AssetSceneError("Blender render did not produce the exact expected frame sequence")
        expected_frames = set(range(frame_range["start"], frame_range["end"] + 1))
        frame_paths = [Path(item) for item in result.get("frames", [])]
        frame_numbers = set()
        for frame_path in frame_paths:
            match = __import__("re").fullmatch(r"frame_(\d+)\.png", frame_path.name)
            if not match or not frame_path.is_file() or not frame_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
                raise AssetSceneError("Blender asset scene contains a missing or invalid PNG frame")
            frame_numbers.add(int(match.group(1)))
        if frame_numbers != expected_frames:
            raise AssetSceneError("Blender asset scene frame numbering does not match its declared range")
        blend_file = output_dir / "scene.blend"
        if not blend_file.is_file() or blend_file.stat().st_size < 1024:
            raise AssetSceneError("Blender did not persist a reopenable native scene.blend project")
        result["blend_file"] = str(blend_file)
        result["blend_file_size_bytes"] = blend_file.stat().st_size
        result["blend_sha256"] = _sha256(blend_file)
        return result
