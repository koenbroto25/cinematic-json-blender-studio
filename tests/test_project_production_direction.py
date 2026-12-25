from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cinematic_studio.core.project import Project, ProjectError
from argparse import Namespace
from cinematic_studio.cli.main import _project_output_format, cmd_project_set_production


class ProjectProductionDirectionTests(unittest.TestCase):
    def test_new_project_has_unapproved_production_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Project(Path(directory) / "project")
            project.create()
            selection = project.load()["production_direction"]
            self.assertEqual("hybrid_2d_3d", selection["production_type"])
            self.assertEqual("hybrid_data_storytelling", selection["style_id"])
            self.assertEqual("landscape_1080p_24", selection["format_id"])
            self.assertEqual("NOT_APPROVED", selection["approval_status"])

    def test_valid_selection_is_persisted_but_not_approved(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Project(Path(directory) / "project")
            project.create()
            selection = project.set_production_direction(
                production_type="cinematic_3d",
                style_id="cinematic_learning_world_3d",
                format_id="portrait_1080x1920_30",
            )
            self.assertEqual("cinematic_3d", selection["production_type"])
            self.assertEqual("NOT_APPROVED", project.load()["production_direction"]["approval_status"])

    def test_cli_configures_project_production_direction(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Project(Path(directory) / "project")
            project.create()
            result = cmd_project_set_production(Namespace(
                root=str(project.root),
                production_type="cinematic_3d",
                style="cinematic_learning_world_3d",
                format="square_1080_30",
            ))
            self.assertEqual(0, result)
            self.assertEqual("square_1080_30", project.load()["production_direction"]["format_id"])

    def test_project_format_resolves_to_registered_renderer_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Project(Path(directory) / "project")
            project.create()
            project.set_production_direction(
                production_type="cinematic_3d",
                style_id="cinematic_learning_world_3d",
                format_id="portrait_1080x1920_30",
            )
            output_format = _project_output_format(str(project.root))
            self.assertEqual(1080, output_format["width"])
            self.assertEqual(1920, output_format["height"])
            self.assertEqual(30, output_format["fps_num"])

    def test_incompatible_selection_is_rejected_without_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Project(Path(directory) / "project")
            project.create()
            before = project.load()["production_direction"]
            with self.assertRaises(ProjectError):
                project.set_production_direction(
                    production_type="cinematic_3d",
                    style_id="illustrated_learning_motion_2d",
                    format_id="landscape_1080p_24",
                )
            self.assertEqual(before, project.load()["production_direction"])


if __name__ == "__main__":
    unittest.main()
