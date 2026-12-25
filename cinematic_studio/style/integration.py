"""Style profile integration with rendering pipeline — P4."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..renderers.blender_worker import BlenderJob
from ..renderers.svg_renderer import SVGFrame, SVGRenderer
from ..timeline.timebase import Timebase
from .profiles import get_profile, list_priority_profiles, STYLE_PROFILES


@dataclass
class StyleRenderContext:
    """Rendering context derived from a style profile."""

    profile_id: str
    profile_name: str
    kind: str
    blender_engine: str
    blender_samples: int
    svg_font_family: str
    svg_font_size: int
    palette: list[str]
    quality_checks: list[str]
    timebase: Timebase


def build_render_context(profile_id: str, fps_num: int = 24, fps_den: int = 1) -> StyleRenderContext:
    """Build a rendering context from a style profile."""
    profile = get_profile(profile_id)
    return StyleRenderContext(
        profile_id=profile.id,
        profile_name=profile.name,
        kind=profile.kind,
        blender_engine=profile.blender_engine,
        blender_samples=profile.blender_samples,
        svg_font_family=profile.svg_font_family,
        svg_font_size=profile.svg_font_size,
        palette=profile.palette,
        quality_checks=profile.quality_checks,
        timebase=Timebase(fps_num, fps_den),
    )


def blender_job_from_context(context: StyleRenderContext,
                             frame_start: int = 0,
                             frame_end: int = 23,
                             resolution_x: int = 1920,
                             resolution_y: int = 1080) -> BlenderJob:
    """Create a BlenderJob from a style render context."""
    return BlenderJob(
        engine=context.blender_engine,
        resolution_x=resolution_x,
        resolution_y=resolution_y,
        fps=context.timebase.fps_num,
        fps_base=context.timebase.fps_den,
        frame_start=frame_start,
        frame_end=frame_end,
        samples=context.blender_samples,
        device="CPU",
    )


def svg_frame_from_context(context: StyleRenderContext,
                           index: int,
                           text_lines: list[str],
                           output_dir: Path) -> SVGFrame:
    """Create an SVG frame from a style render context."""
    renderer = SVGRenderer()
    return renderer.render_text_frame(
        index=index,
        text_lines=text_lines,
        output_dir=output_dir,
        width=1920,
        height=1080,
        font_size=context.svg_font_size,
    )


def visual_layers_for_profile(profile_id: str) -> list[str]:
    """Return the visual layers used by a profile."""
    profile = get_profile(profile_id)
    layers: list[str] = []
    if profile.kind in ("3d", "hybrid"):
        layers.append("blender_3d")
    if profile.kind in ("2d", "hybrid"):
        layers.append("svg_2d")
    return layers


def list_all_profile_configs() -> list[dict[str, Any]]:
    """List all style profile configurations for documentation."""
    return [p.to_dict() for p in STYLE_PROFILES.values()]
