from __future__ import annotations

import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from cinematic_studio.audio.narration import NarrationError, NarrationRequest, PiperNarrator


class PiperNarratorTests(unittest.TestCase):
    def test_request_rejects_empty_text(self):
        with self.assertRaises(NarrationError):
            NarrationRequest("", "voice-en", "en-US", Path("voice.onnx"), Path("out.wav"))

    def test_detect_requires_local_executable(self):
        with patch("cinematic_studio.audio.narration.shutil.which", return_value=None):
            with self.assertRaises(NarrationError):
                PiperNarrator().detect()

    def test_synthesis_validates_wav_and_returns_hashes_without_auto_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model = root / "voice.onnx"
            model.write_bytes(b"local-model-fixture")
            Path(str(model) + ".json").write_text('{"audio":{"sample_rate":22050}}', encoding="utf-8")
            output = root / "narration.wav"

            def fake_run(command, **kwargs):
                with wave.open(str(output), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(22050)
                    wav.writeframes(b"\x00\x00" * 2205)
                class Result:
                    returncode = 0
                    stderr = ""
                return Result()

            with patch("cinematic_studio.audio.narration.shutil.which", return_value="/usr/bin/piper"), \
                 patch("cinematic_studio.audio.narration.subprocess.run", side_effect=fake_run):
                request = NarrationRequest("Hello world.", "en_US-lessac-medium", "en-US", model, output)
                result = PiperNarrator().synthesize(request)

            self.assertEqual("success", result["status"])
            self.assertEqual("NOT_APPROVED", result["approval_status"])
            self.assertEqual(0.1, result["audio"]["duration_seconds"])
            self.assertEqual(64, len(result["audio_sha256"]))

    def test_synthesis_rejects_missing_voice_config_sidecar(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model = root / "voice.onnx"
            model.write_bytes(b"local-model-fixture")
            with patch("cinematic_studio.audio.narration.shutil.which", return_value="/usr/bin/piper"):
                request = NarrationRequest("Hello", "voice", "en", model, root / "out.wav")
                with self.assertRaises(NarrationError):
                    PiperNarrator().synthesize(request)

    def test_synthesis_rejects_missing_model(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("cinematic_studio.audio.narration.shutil.which", return_value="/usr/bin/piper"):
                request = NarrationRequest("Hello", "voice", "en", Path(directory) / "missing.onnx", Path(directory) / "out.wav")
                with self.assertRaises(NarrationError):
                    PiperNarrator().synthesize(request)


if __name__ == "__main__":
    unittest.main()
