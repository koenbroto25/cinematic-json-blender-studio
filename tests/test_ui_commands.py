import unittest
from cinematic_studio.ui.commands import RenderCommandError, build_render_command

class RenderCommandTests(unittest.TestCase):
    def test_paths_are_separate_argv_values(self):
        command = build_render_command("python", "folder with spaces/prod.json", "frames dir", "final video.mp4", blender_path="C:/Program Files/Blender/blender.exe", audio_path="reviewed audio.wav")
        self.assertIn("folder with spaces/prod.json", command)
        self.assertIn("C:/Program Files/Blender/blender.exe", command)
        self.assertIn("reviewed audio.wav", command)
        self.assertEqual("render-production", command[3])

    def test_rejects_empty_required_path(self):
        with self.assertRaises(RenderCommandError):
            build_render_command("python", "", "frames", "out.mp4")

if __name__ == "__main__":
    unittest.main()
