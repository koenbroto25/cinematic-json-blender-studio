import unittest
from pathlib import Path
from cinematic_studio.ui.commands import RenderCommandError, build_render_command, build_orchestrator_command

class RenderCommandTests(unittest.TestCase):
    def test_paths_are_separate_argv_values(self):
        command = build_render_command("python", "folder with spaces/prod.json", "frames dir", "final video.mp4", blender_path="C:/Program Files/Blender/blender.exe", audio_path="reviewed audio.wav")
        self.assertIn(str(Path("folder with spaces/prod.json")), command)
        self.assertIn(str(Path("C:/Program Files/Blender/blender.exe")), command)
        self.assertIn(str(Path("reviewed audio.wav")), command)
        self.assertEqual("render-production", command[3])

    def test_rejects_empty_required_path(self):
        with self.assertRaises(RenderCommandError):
            build_render_command("python", "", "frames", "out.mp4")

    def test_orchestrator_command_uses_safe_separate_arguments(self):
        command = build_orchestrator_command(
            "python", "project/prod file.json", "project/jobs", "out/final.mp4",
            blender_path="C:/Program Files/Blender/blender.exe", audio_path="reviewed.wav",
            job_id="12345678-1234-4234-8234-123456789abc", resume=True,
        )
        self.assertEqual("run-production", command[3])
        self.assertIn("--workspace", command)
        self.assertIn(str(Path("project/jobs")), command)
        self.assertIn("--resume", command)
        self.assertIn(str(Path("C:/Program Files/Blender/blender.exe")), command)

if __name__ == "__main__":
    unittest.main()
