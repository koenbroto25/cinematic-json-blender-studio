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
            def fake_run(command, capture_output, text, timeout):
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


    def test_compose_layers_uses_three_synchronized_sequences(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "hybrid.mp4"
            captured = {}
            def fake_run(command, capture_output, text, timeout):
                captured["command"] = command
                Path(command[-1]).write_bytes(b"hybrid-mp4")
                class Result:
                    returncode = 0
                    stderr = ""
                return Result()
            with patch("cinematic_studio.ffmpeg.subprocess.run", side_effect=fake_run):
                result = FFmpegPipeline().compose_layers(
                    "base/frame_%04d.png", "blender/frame_%04d.png",
                    "overlay/frame_%04d.png", output,
                    ExportSpec(width=640, height=360), start_frame=4, frame_count=8,
                )
            command = captured["command"]
            self.assertEqual(3, command.count("-i"))
            self.assertIn("overlay=shortest=1:format=auto", command[command.index("-filter_complex") + 1])
            self.assertEqual("8", command[command.index("-frames:v") + 1])
            self.assertEqual("success", result["status"])
            self.assertEqual(64, len(result["output_sha256"]))

    def test_mux_audio_requires_both_streams_and_hashes_output(self):
        with tempfile.TemporaryDirectory() as td:
            video = Path(td) / "video.mp4"
            audio = Path(td) / "reviewed.wav"
            output = Path(td) / "final.mp4"
            video.write_bytes(b"video")
            audio.write_bytes(b"audio")
            pipeline = FFmpegPipeline()
            def fake_run(command, capture_output, text, timeout):
                Path(command[-1]).write_bytes(b"muxed")
                class Result:
                    returncode = 0
                    stderr = ""
                return Result()
            with patch("cinematic_studio.ffmpeg.subprocess.run", side_effect=fake_run), patch.object(
                pipeline, "probe", return_value={"streams": [{"codec_type": "video"}, {"codec_type": "audio"}]}
            ):
                result = pipeline.mux_audio(video, audio, output)
            self.assertEqual("success", result["status"])
            self.assertEqual(["audio", "video"], result["streams"])
            self.assertEqual(64, len(result["output_sha256"]))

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
