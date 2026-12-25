from __future__ import annotations

import unittest

from cinematic_studio.ai.task_validation import TaskOutputValidator


class TaskOutputValidatorTests(unittest.TestCase):
    def setUp(self):
        self.validator = TaskOutputValidator()

    def test_valid_brief_requires_declared_source_references(self):
        result = self.validator.validate("VISUAL_PRODUCTION_BRIEF", {
            "summary": "Visual brief",
            "source_supported_points": [{
                "statement": "Source-supported statement",
                "source_reference_ids": ["src-1"],
            }],
            "visual_opportunities": [{
                "opportunity": "Wide establishing shot",
                "rationale": "Shows spatial scale",
                "is_interpretation": True,
            }],
            "uncertainties": [],
            "questions": [],
            "source_references": ["src-1"],
        })
        self.assertTrue(result["valid"])
        self.assertEqual("REVIEW_REQUIRED", result["status"])
        self.assertEqual("NOT_APPROVED", result["approval_status"])

    def test_brief_rejects_undeclared_source_reference(self):
        result = self.validator.validate("VISUAL_PRODUCTION_BRIEF", {
            "summary": "Visual brief",
            "source_supported_points": [{
                "statement": "Claim",
                "source_reference_ids": ["missing"],
            }],
            "visual_opportunities": [],
            "uncertainties": [],
            "questions": [],
            "source_references": ["src-1"],
        })
        self.assertFalse(result["valid"])
        self.assertIn("missing from source_references", " ".join(result["errors"]))

    def test_scene_spec_rejects_unresolved_targets_and_out_of_range_frames(self):
        result = self.validator.validate("SCENE_SPECIFICATION", {
            "scene_id": "scene-1",
            "frame_rate": {"numerator": 24, "denominator": 1},
            "duration_frames": 24,
            "assets": [],
            "objects": [{
                "object_id": "obj-1", "primitive": "cube", "properties": {}
            }],
            "operations": [{
                "operation_id": "op-1", "adapter": "blender.set_transform",
                "target_id": "missing", "start_frame": 0, "end_frame": 24,
                "parameters": {},
            }],
        })
        self.assertFalse(result["valid"])
        self.assertIn("target does not resolve", " ".join(result["errors"]))
        self.assertIn("inside duration_frames", " ".join(result["errors"]))

    def test_executable_payload_keys_are_rejected(self):
        result = self.validator.validate("STYLE_ADAPTATION", {
            "source_style_id": "cinematic_3d_explainer",
            "target_style_id": "cinematic_learning_world_3d",
            "preserved_source_elements": [],
            "visual_transformations": [{
                "element": "camera", "transformation": "orbit", "reason": "depth",
                "script": "print('unsafe')",
            }],
            "format_id": "landscape_1080p_24",
            "uncertainties": [],
        })
        self.assertFalse(result["valid"])
        self.assertIn("executable or tool-invocation", " ".join(result["errors"]))

    def test_unknown_task_fails_closed(self):
        with self.assertRaises(ValueError):
            self.validator.validate("UNKNOWN_TASK", {})


if __name__ == "__main__":
    unittest.main()
