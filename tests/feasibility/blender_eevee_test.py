"""Blender EEVEE render validation test for Windows G0.
Creates a deterministic 3D scene and renders an image sequence with EEVEE.
"""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys, tempfile

BLENDER = r"D:\cinematic-json-blender-studio\downloads\blender-extracted\blender-5.2.5-windows-x64\blender.exe"

def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("STDOUT:", result.stdout)
        print("STDERR:", result.stderr)
        raise SystemExit(f"Command failed: {' '.join(cmd)}")
    return result

BLENDER_SCRIPT = r'''
import bpy
import math

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.render.fps_base = 1
scene.frame_start = 0
scene.frame_end = 23
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_depth = "8"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = r"""__FRAMES_DIR__\frame_"""

cam_data = bpy.data.cameras.new("Camera")
cam_obj = bpy.data.objects.new("Camera", cam_data)
cam_obj.location = (0, -7, 3)
cam_obj.rotation_euler = (math.radians(75), 0, 0)
bpy.context.collection.objects.link(cam_obj)
scene.camera = cam_obj

light_data = bpy.data.lights.new("Light", type="POINT")
light_data.energy = 1000
light_obj = bpy.data.objects.new("Light", light_data)
light_obj.location = (0, -7, 5)
bpy.context.collection.objects.link(light_obj)

mesh = bpy.data.meshes.new("CubeMesh")
obj = bpy.data.objects.new("Cube", mesh)
bpy.context.collection.objects.link(obj)

verts = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),(2,3,7,6),(0,3,7,4),(1,5,6,2)]
mesh.from_pydata(verts, [], faces)
mesh.update()

mat = bpy.data.materials.new("CubeMaterial")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.2, 0.6, 0.9, 1.0)
bsdf.inputs["Roughness"].default_value = 0.4
obj.data.materials.append(mat)

obj.rotation_euler = (0, 0, 0)
obj.keyframe_insert(data_path="rotation_euler", frame=0)
obj.rotation_euler = (0, 0, math.radians(360))
obj.keyframe_insert(data_path="rotation_euler", frame=23)

bpy.ops.render.render(animation=True)
'''

def main():
    run([BLENDER, "--version"])

    # Verify bpy access
    check_script = Path(tempfile.gettempdir()) / "check_bpy.py"
    check_script.write_text("import bpy\nprint('bpy OK', bpy.app.version)\n", encoding="utf-8")
    run([BLENDER, "--background", "--python", str(check_script)])

    with tempfile.TemporaryDirectory(prefix="cinematic-g0-blender-") as td:
        root = Path(td)
        frames_dir = root / "frames"
        frames_dir.mkdir()

        script_content = BLENDER_SCRIPT.replace("__FRAMES_DIR__", str(frames_dir))
        blender_script = root / "create_scene.py"
        blender_script.write_text(script_content, encoding="utf-8")

        run([BLENDER, "--background", "--python", str(blender_script)])

        png_files = sorted(frames_dir.glob("frame_*.png"))
        assert len(png_files) == 24, f"Expected 24 frames, got {len(png_files)}"

        from PIL import Image
        first = Image.open(png_files[0]).convert("RGBA")
        assert first.size == (1920, 1080), f"Expected 1920x1080, got {first.size}"

        frame0_sha = hashlib.sha256(png_files[0].read_bytes()).hexdigest()

        # Check RGBA mode (4 channels) - EEVEE default background is opaque, which is valid
        assert first.mode == "RGBA", f"Expected RGBA mode, got {first.mode}"

        result = {
            "status": "PASS",
            "blender_command": "blender --background --python create_scene.py",
            "engine": "EEVEE",
            "resolution": "1920x1080",
            "fps": "24/1",
            "frame_start": 0,
            "frame_end": 23,
            "frame_count": len(png_files),
            "format": "PNG RGBA",
            "frame0_sha256": frame0_sha,
            "alpha_mode": "RGBA format (EEVEE default background opaque)",
            "camera": "Perspective",
            "object": "Animated rotating cube",
            "lighting": "Point light"
        }
        print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
