from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from unittest.mock import Mock
from pathlib import Path

from cinematic_studio.assets.catalog import AssetCatalog
from cinematic_studio.renderers.asset_scene_composer import AssetSceneComposer, AssetSceneError


class AssetSceneComposerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "project"
        data = b"glb scene asset"
        source = Path(self.temp.name) / "source"
        source.mkdir()
        (source / "environment.glb").write_bytes(data)
        self.catalog = AssetCatalog(self.root, "project-1")
        metadata = {
            "asset_id": "environment-1", "version": "1.0.0", "category": "environment",
            "title": "Test Environment", "source_url": "https://example.invalid/env",
            "license": {"status": "verified", "identifier": "CC0-1.0", "url": "https://example.invalid/license",
                        "evidence_ref": "license-1", "attribution_text": None},
            "files": [{"filename": "environment.glb", "format": "glb", "size_bytes": len(data),
                       "sha256": hashlib.sha256(data).hexdigest()}],
            "blender_compatibility": {"minimum_version": "4.2", "maximum_version": None, "tested_versions": []},
            "dependencies": [], "tags": ["environment"], "installed_status": "catalogued",
        }
        self.catalog.add(metadata)
        self.catalog.stage_install("environment-1", "1.0.0", source,
                                   owner_approved=True, approval_id="stage-grant")
        installed = self.catalog.install_staged("environment-1", "1.0.0",
                                                owner_approved=True, approval_id="install-grant")
        manifest = json.loads((self.root / "manifests" / "project_assets.json").read_text())
        self.binding_sha = manifest["assets"][0]["sha256"]
        self.scene = {
            "scene_version": "1.0.0", "scene_id": "scene-1", "project_id": "project-1",
            "blender_version": "4.2", "frame_rate": {"numerator": 24, "denominator": 1},
            "frame_range": {"start": 1, "end": 24},
            "asset_bindings": [{"asset_id": "environment-1", "version": "1.0.0",
                                "sha256": self.binding_sha, "role": "environment"}],
            "objects": [
                {"object_id": "env-object", "kind": "asset", "asset_id": "environment-1",
                 "transform": {"location": [0,0,0], "rotation": [0,0,0], "scale": [1,1,1]}},
                {"object_id": "camera-1", "kind": "camera", "transform": {"location": [7,-10,6], "rotation": [0,0,0], "scale": [1,1,1]}},
                {"object_id": "hero", "kind": "primitive", "primitive": "cube",
                 "transform": {"location": [0,0,1], "rotation": [0,0,0], "scale": [1,1,1]}},
            ],
            "animations": [{"animation_id": "anim-1", "target_object_id": "hero", "action_id": "rotate_z",
                            "start_frame": 1, "end_frame": 24}],
            "camera": {"object_id": "camera-1", "movement": "orbit", "target_object_id": "hero"},
            "lights": [{"object_id": "key-light", "light_type": "area", "intensity": 1200}],
            "render_settings": {"engine": "BLENDER_EEVEE_NEXT", "resolution_x": 640,
                                "resolution_y": 360, "fps": 24, "samples": 16},
        }
        self.composer = AssetSceneComposer(self.root)
    def tearDown(self):
        self.temp.cleanup()

    def test_scene_script_resolves_verified_asset_and_uses_trusted_import_ops(self):
        script = self.composer.build_script(self.scene)
        self.assertIn("bpy.context.preferences.filepaths.use_scripts_auto_execute = False", script)
        self.assertIn("bpy.ops.import_scene.gltf", script)
        self.assertIn("bpy.ops.render.render(animation=True)", script)
        self.assertIn("bpy.ops.wm.save_as_mainfile(filepath=blend_path)", script)
        self.assertIn("bpy.ops.file.pack_all()", script)
        self.assertIn('scene["cinematic_asset_ids"]', script)
        self.assertIn('blend_path = os.path.join(__OUTPUT_DIR__, "scene.blend")', script)
        self.assertIn("available_engines = {item.identifier", script)
        self.assertIn('"BLENDER_EEVEE_NEXT": "BLENDER_EEVEE"', script)
        self.assertIn('obj["cinematic_object_id"] = spec["object_id"]', script)
        self.assertIn('obj.name = spec["object_id"]', script)
        self.assertIn("root_objects = [obj for obj in imported if obj.parent not in imported_set]", script)
        self.assertIn('obj.type == "ARMATURE"', script)
        self.assertIn("target.actions = list(source.actions)", script)
        self.assertIn("obj.animation_data.action = action", script)
        self.assertIn("CFG = json.loads(base64.b64decode", script)
        self.assertNotIn("eval(", script)
        self.assertNotIn("exec(", script)


    def test_render_accepts_verified_png_sequence_and_records_blend_hash(self):
        output = self.root / "render-output"
        output.mkdir(parents=True)
        frame_paths = []
        for frame_no in range(1, 25):
            frame = output / f"frame_{frame_no:04d}.png"
            frame.write_bytes(b"\x89PNG\r\n\x1a\nvalid-frame")
            frame_paths.append(str(frame))
        blend = output / "scene.blend"
        blend.write_bytes(b"native-blend" * 200)
        self.composer.build_script = Mock(return_value="trusted-script")
        worker = Mock()
        worker.render.return_value = {"status": "success", "frame_count": 24, "frames": frame_paths}
        result = self.composer.render(self.scene, output, worker=worker)
        self.assertEqual(24, result["frame_count"])
        self.assertEqual(hashlib.sha256(blend.read_bytes()).hexdigest(), result["blend_sha256"])

    def test_render_rejects_invalid_png_signature(self):
        output = self.root / "invalid-render-output"
        output.mkdir(parents=True)
        frame = output / "frame_0001.png"
        frame.write_bytes(b"not-a-png")
        self.composer.build_script = Mock(return_value="trusted-script")
        worker = Mock()
        worker.render.return_value = {"status": "success", "frame_count": 24, "frames": [str(frame)]}
        with self.assertRaisesRegex(AssetSceneError, "invalid PNG"):
            self.composer.render(self.scene, output, worker=worker)

    def test_asset_tampering_blocks_scene_compilation(self):
        asset_file = self.root / "assets" / "library" / "environment-1" / "1.0.0" / "environment.glb"
        asset_file.write_bytes(b"tampered")
        with self.assertRaises(AssetSceneError):
            self.composer.build_script(self.scene)

    def test_scene_rejects_asset_manifest_owned_by_another_project(self):
        manifest = json.loads(self.catalog.manifest_path.read_text(encoding="utf-8"))
        manifest["project_id"] = "different-project"
        self.catalog.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(AssetSceneError, "different project"):
            self.composer.resolve_assets(self.scene)


    def test_uninstalled_or_mismatched_asset_binding_is_rejected(self):
        bad = dict(self.scene)
        bad["asset_bindings"] = [{"asset_id": "missing", "version": "1.0.0",
                                  "sha256": "a" * 64, "role": "environment"}]
        with self.assertRaises(AssetSceneError):
            self.composer.build_script(bad)

