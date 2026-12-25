from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from cinematic_studio.renderers.blender_worker import BlenderWorker
from cinematic_studio.renderers.svg_renderer import SVGRenderer


class RendererToolDiscoveryTests(unittest.TestCase):
    def test_blender_uses_environment_override_before_path_discovery(self):
        with patch.dict(os.environ, {"BLENDER_PATH": "custom/blender.exe"}), patch(
            "cinematic_studio.renderers.blender_worker.shutil.which", return_value="path/blender"
        ):
            self.assertEqual("custom/blender.exe", BlenderWorker().blender_path)

    def test_blender_discovers_executable_on_path(self):
        with patch.dict(os.environ, {"BLENDER_PATH": ""}), patch(
            "cinematic_studio.renderers.blender_worker.shutil.which", return_value="path/blender"
        ):
            self.assertEqual("path/blender", BlenderWorker().blender_path)

    def test_inkscape_uses_environment_override_before_path_discovery(self):
        with patch.dict(os.environ, {"INKSCAPE_PATH": "custom/inkscape.exe"}), patch(
            "cinematic_studio.renderers.svg_renderer.shutil.which", return_value="path/inkscape"
        ):
            self.assertEqual("custom/inkscape.exe", SVGRenderer().inkscape_path)

    def test_inkscape_discovers_executable_on_path(self):
        with patch.dict(os.environ, {"INKSCAPE_PATH": ""}), patch(
            "cinematic_studio.renderers.svg_renderer.shutil.which", return_value="path/inkscape"
        ):
            self.assertEqual("path/inkscape", SVGRenderer().inkscape_path)


if __name__ == "__main__":
    unittest.main()
