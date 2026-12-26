from __future__ import annotations

import json
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

from PIL import Image

from cinematic_studio.qa.render_quality import RenderQualityAssurance


class RenderQualityAssuranceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.qa = RenderQualityAssurance()
    def tearDown(self):
        self.temp.cleanup()

    def test_frame_sequence_reports_count_and_dimensions_and_contact_sheet(self):
        paths = []
        for index in range(3):
            path = self.root / f"frame_{index:04d}.png"
            Image.new("RGB", (64, 36), (index * 60 + 20, 30, 90)).save(path)
            paths.append(path)
        report = self.qa.inspect_frames(paths, expected_count=4, expected_dimensions=(64, 36),
                                        contact_sheet=self.root / "contact.png")
        self.assertEqual("failed", report["status"])
        self.assertTrue((self.root / "contact.png").is_file())
        self.assertIn("frame_count_mismatch", [x["code"] for x in report["findings"]])
        self.assertTrue(report["human_approval_required"])

    def test_uniform_frames_are_flagged_and_repair_tasks_are_only_proposals(self):
        path = self.root / "blank.png"
        Image.new("RGB", (32, 32), (0, 0, 0)).save(path)
        report = self.qa.inspect_frames([path], expected_count=1, expected_dimensions=(32, 32))
        self.assertIn("near_uniform_frame", [x["code"] for x in report["findings"]])
        tasks = self.qa.repair_tasks(report["findings"])
        self.assertEqual("scene_composer", tasks[0]["assigned_agent_id"])
        self.assertFalse(tasks[0]["auto_applied"])

    def test_video_qa_detects_audio_duration_and_start_offset(self):
        video = self.root / "sample.mp4"
        video.write_bytes(b"fixture")
        payload = {
            "format": {"duration": "10.0"},
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "width": 320, "height": 180,
                 "r_frame_rate": "24/1", "duration": "10.0", "start_time": "0.0"},
                {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000", "channels": 2,
                 "channel_layout": "stereo", "duration": "9.2", "start_time": "0.25"},
            ],
        }
        with patch("cinematic_studio.qa.render_quality.subprocess.run",
                   return_value=SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")):
            report = self.qa.inspect_video(video, expected_fps=24, expected_duration_seconds=10,
                                           require_audio=True)
        self.assertEqual("failed", report["status"])
        codes = {item["code"] for item in report["findings"]}
        self.assertIn("audio_duration_mismatch", codes)
        self.assertIn("audio_start_offset", codes)
        self.assertEqual(48000, int(report["audio"]["sample_rate"]))

    def test_video_qa_requires_audio_when_requested(self):
        video = self.root / "silent.mp4"
        video.write_bytes(b"fixture")
        payload = {
            "format": {"duration": "2.0"},
            "streams": [{"codec_type": "video", "codec_name": "h264", "width": 320, "height": 180,
                         "r_frame_rate": "24/1", "duration": "2.0", "start_time": "0.0"}],
        }
        with patch("cinematic_studio.qa.render_quality.subprocess.run",
                   return_value=SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")):
            report = self.qa.inspect_video(video, require_audio=True)
        self.assertEqual("failed", report["status"])
        self.assertIn("audio_stream_missing", {item["code"] for item in report["findings"]})

    def test_empty_sequence_is_failed(self):
        report = self.qa.inspect_frames([], expected_count=2, expected_dimensions=(64, 36))
        self.assertEqual("failed", report["status"])
