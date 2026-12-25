from __future__ import annotations

import unittest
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


if __name__ == "__main__":
    unittest.main()
