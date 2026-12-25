"""End-to-end acceptance tests — P5.

Tests the full production pipeline:
1. Project creation (W1)
2. Prompt composition (W2)
3. JSON schema + semantic validation
4. Blender EEVEE render (W3)
5. SVG/Inkscape render (W4)
6. FFmpeg composition (W6)
7. Output validation with ffprobe
"""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from cinematic_studio.core.project import create_project, open_project  # noqa: E402
from cinematic_studio.core.schema import ProductionContract  # noqa: E402
from cinematic_studio.ai.prompts import PromptComposer  # noqa: E402
from cinematic_studio.renderers.blender_worker import BlenderWorker, BlenderJob  # noqa: E402
from cinematic_studio.renderers.svg_renderer import SVGRenderer, SVGFrame  # noqa: E402
from cinematic_studio.ffmpeg import FFmpegPipeline, ExportSpec  # noqa: E402
from cinematic_studio.qa.security import validate_path_safe  # noqa: E402
from cinematic_studio.style.profiles import get_profile  # noqa: E402
from cinematic_studio.style.integration import build_render_context  # noqa: E402


class EndToEndTests(unittest.TestCase):
    """Full pipeline acceptance tests."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cinematic_e2e_")
        self.project_root = pathlib.Path(self.tmpdir) / "project"

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_project_creation_and_source_import(self):
        """P1: Project creation + source import + SHA256."""
        proj = create_project(self.project_root, "e2e-001")
        self.assertTrue(proj.exists())
        data = proj.load()
        self.assertEqual(data["id"], "e2e-001")
        self.assertEqual(data["style"], "hybrid_2d_3d_cinematic")

        # Test repository URL setting
        proj.set_repository_url("https://github.com/example/concept-repo")
        data = proj.load()
        self.assertEqual(data["repository_url"], "https://github.com/example/concept-repo")

        # Test source import
        src_file = pathlib.Path(self.tmpdir) / "source.csv"
        src_file.write_text("amount,ratio\nRp1.250.000,12,75%", encoding="utf-8")
        sha = proj.add_source("src-001", "csv", src_file)
        self.assertEqual(len(sha), 64)

        source = proj.get_source("src-001")
        self.assertIsNotNone(source)
        self.assertEqual(source["id"], "src-001")
        self.assertEqual(source["sha256"], sha)

    def test_path_traversal_protection(self):
        """W7: Path traversal protection."""
        proj = create_project(self.project_root, "sec-001")
        # Safe path
        safe = proj.is_path_safe(pathlib.Path("sources/data/file.csv"))
        self.assertTrue(safe)
        # Unsafe path traversal
        unsafe = proj.is_path_safe(pathlib.Path("../../../etc/passwd"))
        self.assertFalse(unsafe)

    def test_prompt_composition_and_validation(self):
        """W2: Prompt composition + schema + semantic validation."""
        schema_path = ROOT / "schemas" / "production.schema.json"
        composer = PromptComposer(schema_path)
        packet = composer.compose_packet(
            task_id="BRIEF_ANALYSIS",
            project_constraints={"style": "hybrid_2d_3d_cinematic", "fps": 24},
            approved_context={},
            source_facts=[
                {"id": "fact-001", "source_id": "src-001", "source_locator": "row:1",
                 "display_string": "Rp1.250.000", "unit": "IDR", "locale": "id-ID",
                 "verification": "source_verified"}
            ],
            reference_ids=["src-001"],
        )
        self.assertEqual(packet["task_id"], "BRIEF_ANALYSIS")
        self.assertEqual(packet["schema_version"], "1.0.0")
        self.assertEqual(
            packet["schema_id"],
            "https://cinematic-json-blender-studio.local/schema/production-1.0.0.json",
        )
        self.assertIsNotNone(packet["prompt_template_hash"])

        # Validate a production JSON against schema + semantics
        contract = ProductionContract()
        valid_fixture = json.loads(
            (ROOT / "tests" / "fixtures" / "production-valid-minimal.json").read_text(encoding="utf-8")
        )
        result = contract.validate(valid_fixture)
        self.assertEqual(result["schema"], [])
        self.assertEqual(result["semantic"], [])
        self.assertTrue(contract.is_valid(valid_fixture))

    def test_blender_eeeve_render_e2e(self):
        """W3: Blender EEVEE render end-to-end."""
        worker = BlenderWorker()
        detect_info = worker.detect()
        self.assertRegex(detect_info["version"], r"^5\.\d+\.\d+$")

        job = BlenderJob(
            engine="BLENDER_EEVEE",
            resolution_x=320,
            resolution_y=180,
            fps=24,
            fps_base=1,
            frame_start=0,
            frame_end=2,
            samples=8,
        )

        scene_script = r'''
import bpy
import math

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = __RES_X__
scene.render.resolution_y = __RES_Y__
scene.render.fps = __FPS__
scene.render.fps_base = __FPS_BASE__
scene.frame_start = 0
scene.frame_end = 2
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = r"""__OUTPUT_DIR__\frame_"""

cam = bpy.data.cameras.new("Camera")
cam_obj = bpy.data.objects.new("Camera", cam)
cam_obj.location = (0, -3, 2)
cam_obj.rotation_euler = (math.radians(75), 0, 0)
bpy.context.collection.objects.link(cam_obj)
scene.camera = cam_obj

mesh = bpy.data.meshes.new("Cube")
obj = bpy.data.objects.new("Cube", mesh)
bpy.context.collection.objects.link(obj)
verts = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),(2,3,7,6),(0,3,7,4),(1,5,6,2)]
mesh.from_pydata(verts, [], faces)
mesh.update()

mat = bpy.data.materials.new("Mat")
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.2, 0.6, 0.9, 1.0)
obj.data.materials.append(mat)

obj.rotation_euler = (0, 0, 0)
obj.keyframe_insert(data_path="rotation_euler", frame=0)
obj.rotation_euler = (0, 0, math.radians(360))
obj.keyframe_insert(data_path="rotation_euler", frame=2)

bpy.ops.render.render(animation=True)
'''

        output_dir = pathlib.Path(self.tmpdir) / "blender_output"
        result = worker.render(job, scene_script, output_dir)
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["frame_count"], 3)
        self.assertTrue(result["retries"] == 0)
        progress = worker.get_last_progress()
        self.assertIsNotNone(progress)
        self.assertEqual(progress["status"], "success")

    def test_svg_render_e2e(self):
        """W4: SVG/Inkscape render end-to-end with exact strings."""
        renderer = SVGRenderer()
        detect_info = renderer.detect()
        self.assertIn("1.4", detect_info["version"])

        exact_strings = ["Rp1.250.000", "12,75%", "0,005", "01/02/2026"]
        output_dir = pathlib.Path(self.tmpdir) / "svg_output"

        frames = []
        for i, text in enumerate(exact_strings):
            frame = renderer.render_text_frame(
                index=i,
                text_lines=[text],
                output_dir=output_dir,
                width=1920,
                height=1080,
            )
            frames.append(frame)

        result = renderer.render_sequence(frames, output_dir)
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["frame_count"], 4)

        # Verify alpha preserved (transparent background)
        from PIL import Image
        first = Image.open(pathlib.Path(result["frames"][0]["png"])).convert("RGBA")
        self.assertEqual(first.size, (1920, 1080))
        self.assertEqual(first.getpixel((0, 0))[3], 0)  # transparent background

    def test_ffmpeg_composition_e2e(self):
        """W6: FFmpeg composition + validation end-to-end."""
        pipeline = FFmpegPipeline()
        pipeline.detect()

        output_dir = pathlib.Path(self.tmpdir) / "ffmpeg_output"
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate test frames
        from PIL import Image
        for i in range(8):
            img = Image.new("RGBA", (1920, 1080), (32, 51, 75, 255))
            img.save(output_dir / f"frame_{i:04d}.png")

        # Encode sequence
        spec = ExportSpec.final()
        spec.width = 1920
        spec.height = 1080
        spec.fps_num = 24
        spec.fps_den = 1

        result = pipeline.encode_sequence(
            str(output_dir / "frame_%04d.png"),
            output_dir / "output.mp4",
            spec,
            start_frame=0,
        )
        self.assertEqual(result["status"], "success")

        # Validate output
        validation = pipeline.validate_output(
            output_dir / "output.mp4",
            expected_width=1920,
            expected_height=1080,
            expected_fps_num=24,
            expected_fps_den=1,
            expected_frames=8,
        )
        self.assertTrue(validation["valid"], f"Validation errors: {validation['errors']}")

    def test_style_profile_integration_e2e(self):
        """P4: Style profile integration with rendering pipeline."""
        profile = get_profile("cinematic_learning_world_3d")
        self.assertTrue(len(profile.validate()) == 0)

        ctx = build_render_context("cinematic_learning_world_3d", fps_num=24, fps_den=1)
        self.assertEqual(ctx.kind, "3d")
        self.assertEqual(ctx.blender_engine, "BLENDER_EEVEE")

        # Verify profile determines visual layers
        from cinematic_studio.style.integration import visual_layers_for_profile
        layers = visual_layers_for_profile("cinematic_learning_world_3d")
        self.assertEqual(layers, ["blender_3d"])

        hybrid_layers = visual_layers_for_profile("hybrid_data_storytelling")
        self.assertEqual(set(hybrid_layers), {"blender_3d", "svg_2d"})

    def test_security_e2e(self):
        """W7: Security validation end-to-end."""
        proj = create_project(self.project_root, "sec-002")
        safe_path = validate_path_safe(proj.root, "sources/data/file.csv")
        self.assertTrue(safe_path.is_relative_to(proj.root))

        # Path traversal should raise
        from cinematic_studio.qa.security import SecurityError
        with self.assertRaises(SecurityError):
            validate_path_safe(proj.root, "../../../etc/passwd")

    def test_full_pipeline_frame_consistency(self):
        """P5: Frame count, FPS, resolution consistency across pipeline."""
        # All renderers share 1920x1080, 24/1 fps
        blender_job = BlenderJob(engine="BLENDER_EEVEE", resolution_x=1920, resolution_y=1080, fps=24, fps_base=1, frame_start=0, frame_end=23)
        self.assertEqual(blender_job.resolution_x, 1920)
        self.assertEqual(blender_job.resolution_y, 1080)
        self.assertEqual(blender_job.fps, 24)

        spec = ExportSpec.final()
        self.assertEqual(spec.width, 1920)
        self.assertEqual(spec.height, 1080)
        self.assertEqual(spec.fps_num, 24)
        self.assertEqual(spec.fps_den, 1)

        # Profile context matches
        ctx = build_render_context("hybrid_data_storytelling")
        self.assertEqual(ctx.timebase.fps_num, 24)
        self.assertEqual(ctx.timebase.fps_den, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
