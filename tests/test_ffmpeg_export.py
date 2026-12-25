"""FFmpeg export command and output verification tests."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cinematic_studio.ffmpeg import ExportSpec, FFmpegError, FFmpegPipeline

class FFmpegExportTests(unittest.TestCase):
    def test_encode_uses_overwrite_before_output_and_verifies_file(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "final.mp4"
            captured = {}
            def fake_run(command, capture_output, text):
                captured['command'] = command
                Path(command[-1]).write_bytes(b'mp4-test')
                class Result:
                    returncode = 0
                    stderr = ''
                return Result()
            with patch("cinematic_studio.ffmpeg.subprocess.run", side_effect=fake_run):
                result = FFmpegPipeline().encode_sequence("frame_%04d.png", output, ExportSpec(width=640, height=360), start_frame=4)
            command = captured['command']
            self.assertLess(command.index('-y'), command.index(str(output)))
            self.assertTrue(any(arg.startswith('scale=640:360') for arg in command))
            self.assertEqual(result['status'], 'success')
            self.assertEqual(len(result['output_sha256']), 64)

    def test_invalid_dimensions_are_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(FFmpegError):
                FFmpegPipeline().encode_sequence("frame_%04d.png", Path(td) / "x.mp4", ExportSpec(width=0))

    def test_missing_output_after_success_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with patch("cinematic_studio.ffmpeg.subprocess.run") as run:
                run.return_value.returncode = 0
                run.return_value.stderr = ''
                with self.assertRaisesRegex(FFmpegError, "missing or empty"):
                    FFmpegPipeline().encode_sequence("frame_%04d.png", Path(td) / "x.mp4", ExportSpec())

if __name__ == '__main__':
    unittest.main()
