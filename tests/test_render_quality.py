from __future__ import annotations

import tempfile
import unittest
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

    def test_empty_sequence_is_failed(self):
        report = self.qa.inspect_frames([], expected_count=2, expected_dimensions=(64, 36))
        self.assertEqual("failed", report["status"])
