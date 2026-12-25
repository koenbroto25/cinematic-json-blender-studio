from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cinematic_studio.core.project import Project, ProjectError


class ProjectLifecycleHardeningTests(unittest.TestCase):
    def test_source_import_is_unique_and_uses_project_relative_path(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            project = Project(base / "project")
            project.create()
            source = base / "source.txt"
            source.write_text("source bytes", encoding="utf-8")
            digest = project.add_source("source-1", "other", source)
            record = project.get_source("source-1")
            self.assertEqual(digest, record["sha256"])
            self.assertFalse(Path(record["path"]).is_absolute())
            self.assertEqual("source bytes", (project.root / record["path"]).read_text(encoding="utf-8"))

    def test_duplicate_source_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            project = Project(base / "project")
            project.create()
            source = base / "source.txt"
            source.write_text("data", encoding="utf-8")
            project.add_source("source-1", "other", source)
            with self.assertRaisesRegex(ProjectError, "already exists"):
                project.add_source("source-1", "other", source)

    def test_source_id_path_injection_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            project = Project(base / "project")
            project.create()
            source = base / "source.txt"
            source.write_text("data", encoding="utf-8")
            with self.assertRaisesRegex(ProjectError, "source_id"):
                project.add_source("../outside", "other", source)


if __name__ == "__main__":
    unittest.main()
