from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cinematic_studio.ffmpeg import FFmpegError, FFmpegPipeline


class AudioMixTests(unittest.TestCase):
    def test_requires_narration_track(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FFmpegError):
                FFmpegPipeline().mix_audio_tracks([], [], Path(directory) / "mix.wav")

    def test_rejects_missing_audio_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FFmpegError):
                FFmpegPipeline().mix_audio_tracks(
                    [Path(directory) / "missing.wav"], [], Path(directory) / "mix.wav"
                )

    def test_music_is_ducked_under_narration_and_output_is_hashed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            narration = root / "voice.wav"
            music = root / "music.wav"
            output = root / "mix.m4a"
            narration.write_bytes(b"voice-fixture")
            music.write_bytes(b"music-fixture")

            def fake_run(command, **kwargs):
                output.write_bytes(b"mixed-audio-fixture")
                class Result:
                    returncode = 0
                    stderr = ""
                return Result()

            with patch("cinematic_studio.ffmpeg.subprocess.run", side_effect=fake_run) as run:
                result = FFmpegPipeline().mix_audio_tracks(
                    [narration], [music], output, sample_rate=48000
                )

            command = run.call_args.args[0]
            filter_graph = command[command.index("-filter_complex") + 1]
            self.assertIn("sidechaincompress", filter_graph)
            self.assertIn("alimiter", filter_graph)
            self.assertTrue(result["music_ducking"])
            self.assertEqual(64, len(result["output_sha256"]))

    def test_rejects_unsupported_sample_rate(self):
        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / "voice.wav"
            audio.write_bytes(b"voice-fixture")
            with self.assertRaises(FFmpegError):
                FFmpegPipeline().mix_audio_tracks(
                    [audio], [], Path(directory) / "mix.m4a", sample_rate=32000
                )


if __name__ == "__main__":
    unittest.main()
