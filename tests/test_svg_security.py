from __future__ import annotations

import subprocess
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from cinematic_studio.renderers.svg_renderer import SVGError, SVGRenderer, _validate_svg_document


class SVGSecurityTests(unittest.TestCase):
    def test_text_frame_escapes_markup(self):
        frame = SVGRenderer().render_text_frame(0, ["<script>alert(1)</script>"], Path("."))
        self.assertNotIn("<script>", frame.svg_content)
        self.assertIn("&lt;script&gt;", frame.svg_content)

    def test_rejects_script_element(self):
        with self.assertRaises(SVGError):
            _validate_svg_document('<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>')

    def test_rejects_external_file_reference(self):
        with self.assertRaises(SVGError):
            _validate_svg_document('<svg xmlns="http://www.w3.org/2000/svg"><image href="file:///etc/passwd"/></svg>')

    def test_rejects_doctype_entity(self):
        with self.assertRaises(SVGError):
            _validate_svg_document('<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg>&x;</svg>')

    def test_accepts_plain_svg(self):
        _validate_svg_document('<svg xmlns="http://www.w3.org/2000/svg"><text>safe</text></svg>')


    def test_inkscape_version_probe_timeout_is_reported_as_svg_error(self):
        with patch(
            "cinematic_studio.renderers.svg_renderer.run_bounded",
            side_effect=subprocess.TimeoutExpired(["inkscape", "--version"], 30),
        ) as run:
            with self.assertRaisesRegex(SVGError, "30-second limit"):
                SVGRenderer("inkscape").detect()
        self.assertEqual(30, run.call_args.kwargs["timeout"])

    def test_frame_render_propagates_cooperative_cancellation(self):
        import threading
        from cinematic_studio.core.process import ProcessCancelled
        frame = SVGRenderer().render_text_frame(0, ["safe"], Path("."))
        event = threading.Event()
        with tempfile.TemporaryDirectory() as directory, patch(
            "cinematic_studio.renderers.svg_renderer.run_bounded",
            side_effect=ProcessCancelled("cancelled"),
        ) as run:
            with self.assertRaises(ProcessCancelled):
                SVGRenderer("inkscape").render_sequence([frame], Path(directory), cancel_event=event)
        self.assertIs(run.call_args.kwargs["cancel_event"], event)

    def test_inkscape_frame_render_timeout_is_reported_as_svg_error(self):
        frame = SVGRenderer().render_text_frame(0, ["safe"], Path("."))
        with tempfile.TemporaryDirectory() as directory, patch(
            "cinematic_studio.renderers.svg_renderer.run_bounded",
            side_effect=subprocess.TimeoutExpired(["inkscape"], 120),
        ) as run:
            with self.assertRaisesRegex(SVGError, "frame 0"):
                SVGRenderer("inkscape").render_sequence([frame], Path(directory))
        self.assertEqual(120, run.call_args.kwargs["timeout"])

if __name__ == "__main__":
    unittest.main()
