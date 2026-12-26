"""2D SVG renderer — W4.

Deterministic SVG renderer using Inkscape CLI. Renders exact text, numbers,
charts, tables, diagrams, and labels to RGBA PNG frames.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import re
import html
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from threading import Event

from PIL import Image

from cinematic_studio.core.process import run_bounded

INKSCAPE_DEFAULT = (
    "C:\\Program Files\\Inkscape\\bin\\inkscape.exe"
)


class SVGError(Exception):
    pass


@dataclass
class SVGFrame:
    index: int
    svg_content: str
    width: int = 1920
    height: int = 1080

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "width": self.width,
            "height": self.height,
            "sha256": hashlib.sha256(
                self.svg_content.encode("utf-8")
            ).hexdigest(),
        }


class SVGRenderer:
    """Renders SVG documents to RGBA PNG sequence via Inkscape CLI."""

    def __init__(self, inkscape_path: str | None = None):
        self.inkscape_path = inkscape_path or os.environ.get("INKSCAPE_PATH") or shutil.which("inkscape") or INKSCAPE_DEFAULT

    def detect(self) -> dict[str, Any]:
        try:
            result = run_bounded(
                [self.inkscape_path, "--version"],
                capture_output=True, text=True, timeout=30,
            )
        except subprocess.TimeoutExpired as exc:
            raise SVGError("Inkscape version probe exceeded the 30-second limit") from exc
        if result.returncode != 0:
            raise SVGError(f"Inkscape not found: {self.inkscape_path}")
        version_line = result.stdout.strip().splitlines()[0]
        return {"path": self.inkscape_path, "version": version_line}

    def render_sequence(
        self,
        frames: list[SVGFrame],
        output_dir: Path,
        *,
        cancel_event: Event | None = None,
    ) -> dict[str, Any]:
        """Render a sequence of SVG frames to numbered RGBA PNG files."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        rendered = []
        for frame in frames:
            if frame.width < 16 or frame.height < 16 or frame.width > 16384 or frame.height > 16384:
                raise SVGError("SVG frame dimensions must be between 16 and 16384 pixels")
            _validate_svg_document(frame.svg_content)
            svg_path = output_dir / f"frame_{frame.index:04d}.svg"
            png_path = output_dir / f"frame_{frame.index:04d}.png"
            svg_path.write_text(frame.svg_content, encoding="utf-8")

            try:
                result = run_bounded(
                    [
                        self.inkscape_path,
                        str(svg_path),
                        f"--export-filename={png_path}",
                        f"--export-width={frame.width}",
                        f"--export-height={frame.height}",
                    ],
                    capture_output=True, text=True, timeout=120,
                    **({"cancel_event": cancel_event} if cancel_event is not None else {}),
                )
            except subprocess.TimeoutExpired as exc:
                raise SVGError(
                    f"Inkscape render exceeded the 120-second limit for frame {frame.index}"
                ) from exc
            if result.returncode != 0:
                raise SVGError(
                    f"Inkscape failed for frame {frame.index}: {result.stderr}"
                )

            if not png_path.exists():
                raise SVGError(f"PNG output not created: {png_path}")

            # Verify image properties
            img = Image.open(png_path).convert("RGBA")
            if img.size != (frame.width, frame.height):
                raise SVGError(
                    f"Frame {frame.index}: expected {frame.width}x{frame.height}, got {img.size}"
                )

            rendered.append({
                "index": frame.index,
                "svg": str(svg_path),
                "png": str(png_path),
                "size": img.size,
                "mode": img.mode,
                "sha256": hashlib.sha256(png_path.read_bytes()).hexdigest(),
            })

        return {
            "status": "success",
            "renderer": "Inkscape CLI",
            "frame_count": len(rendered),
            "frames": rendered,
            "output_dir": str(output_dir),
        }

    def render_text_frame(
        self,
        index: int,
        text_lines: list[str],
        output_dir: Path,
        width: int = 1920,
        height: int = 1080,
        font_size: int = 56,
    ) -> SVGFrame:
        """Create a deterministic SVG frame with exact text lines."""
        y_pos = height // 2
        lines_svg = ""
        for line in text_lines:
            lines_svg += (
                f'<text x="{width // 4}" y="{y_pos}" '
                f'font-family="DejaVu Sans" font-size="{font_size}" '
                f'fill="#ffffff">{html.escape(line, quote=False)}</text>\n'
            )
            y_pos += font_size + 20

        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<rect width="{width}" height="{height}" fill="#101827" fill-opacity="0"/>
{lines_svg}
</svg>'''
        return SVGFrame(index=index, svg_content=svg, width=width, height=height)


_FORBIDDEN_SVG = re.compile(
    r"<\s*(?:script|foreignObject|iframe|object|embed)\b|"
    r"<!\s*(?:DOCTYPE|ENTITY)\b|"
    r"(?:href|xlink:href)\s*=\s*['\"]\s*(?:https?:|file:|javascript:|//)",
    re.IGNORECASE,
)


def _validate_svg_document(content: str) -> None:
    """Reject active content and external resource references before Inkscape."""
    if not isinstance(content, str) or not content.strip():
        raise SVGError("SVG document must be a non-empty string")
    if len(content.encode("utf-8")) > 10 * 1024 * 1024:
        raise SVGError("SVG document exceeds the 10 MiB safety limit")
    if _FORBIDDEN_SVG.search(content):
        raise SVGError("SVG contains active content or an external resource reference")
    if not re.search(r"<svg(?:\s|>)", content, re.IGNORECASE):
        raise SVGError("Input is not an SVG document")
