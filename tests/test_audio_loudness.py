"""FFmpeg loudness and true-peak measurement tests."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cinematic_studio.ffmpeg import FFmpegError, FFmpegPipeline


class LoudnessMeasurementTests(unittest.TestCase):
    def test_parses_loudnorm_measurements_without_approving_asset(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "voice.wav"
            source.write_bytes(b"wav")
            payload = {
                "input_i": "-16.4", "input_tp": "-1.2",
                "input_lra": "4.1", "input_thresh": "-26.0",
                "target_offset": "0.1",
            }
            class Result:
                returncode = 0
                stderr = "metadata\n" + json.dumps(payload)
            with patch("cinematic_studio.ffmpeg.subprocess.run", return_value=Result()) as run:
                result = FFmpegPipeline().measure_loudness(source, -16.0, -1.0)
            command = run.call_args.args[0]
            self.assertTrue(any(arg.startswith("loudnorm=I=-16.0:TP=-1.0:LRA=") for arg in command))
            self.assertEqual(result["integrated_lufs"], -16.4)
            self.assertEqual(result["true_peak_dbtp"], -1.2)
            self.assertTrue(result["within_target"])
            self.assertEqual(result["approval_status"], "NOT_APPROVED")

    def test_missing_audio_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(FFmpegError, "not found"):
                FFmpegPipeline().measure_loudness(Path(td) / "missing.wav")

    def test_invalid_measurement_payload_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "voice.wav"
            source.write_bytes(b"wav")
            class Result:
                returncode = 0
                stderr = "no measurement"
            with patch("cinematic_studio.ffmpeg.subprocess.run", return_value=Result()):
                with self.assertRaisesRegex(FFmpegError, "no measurement JSON"):
                    FFmpegPipeline().measure_loudness(source)

    def test_invalid_targets_are_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "voice.wav"
            source.write_bytes(b"wav")
            with self.assertRaisesRegex(FFmpegError, "Target loudness"):
                FFmpegPipeline().measure_loudness(source, -40.0)


if __name__ == "__main__":
    unittest.main()
