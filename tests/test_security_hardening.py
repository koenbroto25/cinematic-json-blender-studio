"""Regression tests for project path confinement."""
import tempfile
import unittest
from pathlib import Path
from cinematic_studio.qa.security import SecurityError, validate_path_safe

class SecurityHardeningTests(unittest.TestCase):
    def test_relative_path_is_accepted(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self.assertEqual(validate_path_safe(root, "assets/image.png"), root.resolve() / "assets/image.png")

    def test_parent_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(SecurityError):
                validate_path_safe(Path(td), "../outside.txt")

    def test_absolute_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(SecurityError):
                validate_path_safe(Path(td), Path(td) / "outside.txt")

    def test_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as outside:
            root = Path(td)
            link = root / "escape"
            try:
                link.symlink_to(Path(outside), target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest('Symlink creation is not permitted on this runner')
            with self.assertRaises(SecurityError):
                validate_path_safe(root, "escape/secret.txt")

if __name__ == '__main__':
    unittest.main()
