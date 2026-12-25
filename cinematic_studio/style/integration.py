"""Style profile integration with rendering pipeline — P4."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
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


def build_style_preview_frame(
    profile_id: str, index: int = 0, title: str = 'Cinematic preview',
    subtitle: str = 'Style direction preview', width: int = 1920, height: int = 1080,
) -> SVGFrame:
    """Build a deterministic, profile-specific SVG style preview (not a final scene)."""
    if width < 16 or height < 16:
        raise ValueError('Preview dimensions must be at least 16 pixels')
    profile = get_profile(profile_id)
    colors = profile.palette
    bg, ink, accent = colors[0], colors[1 % len(colors)], colors[2 % len(colors)]
    title_xml, subtitle_xml = escape(title), escape(subtitle)
    motifs = {
        'cinematic_learning_world_3d': '<circle cx="1450" cy="520" r="250" fill="{a}"/><circle cx="1450" cy="520" r="170" fill="none" stroke="{i}" stroke-width="8"/><path d="M900 820 L1450 250 L1750 820Z" fill="{i}" opacity=".18"/>',
        'illustrated_learning_motion_2d': '<rect x="1120" y="260" width="500" height="500" rx="72" fill="{a}"/><circle cx="1260" cy="420" r="90" fill="{i}"/><path d="M1190 650 L1370 480 L1540 650Z" fill="{i}"/>',
        'cinematic_3d_explainer': '<ellipse cx="1450" cy="520" rx="360" ry="180" fill="none" stroke="{a}" stroke-width="36"/><ellipse cx="1450" cy="520" rx="230" ry="360" fill="none" stroke="{i}" stroke-width="10" transform="rotate(35 1450 520)"/>',
        'hybrid_data_storytelling': '<rect x="1120" y="590" width="110" height="230" fill="{a}"/><rect x="1280" y="430" width="110" height="390" fill="{i}"/><rect x="1440" y="300" width="110" height="520" fill="{a}"/><path d="M1080 520 L1325 360 L1495 240 L1700 320" fill="none" stroke="{i}" stroke-width="18"/>',
        'surreal_digital_world': '<path d="M1400 180 L1700 500 L1400 850 L1100 500Z" fill="{a}"/><path d="M1400 280 L1600 500 L1400 720 L1200 500Z" fill="none" stroke="{i}" stroke-width="24"/><circle cx="1400" cy="500" r="70" fill="{i}"/>',
        'editorial_kinetic_typography': '<text x="1120" y="520" font-size="260" font-weight="900" fill="{a}">Aa</text><rect x="1120" y="600" width="540" height="22" fill="{i}"/><rect x="1120" y="660" width="360" height="22" fill="{i}"/>',
        'playful_clay_tactile_3d': '<circle cx="1320" cy="500" r="210" fill="{a}"/><circle cx="1530" cy="620" r="170" fill="{i}"/><ellipse cx="1410" cy="760" rx="370" ry="55" fill="{i}" opacity=".22"/>',
        'voxel_stylized_game_world': '<g fill="{a}"><rect x="1160" y="380" width="130" height="130"/><rect x="1290" y="250" width="130" height="130"/><rect x="1290" y="510" width="130" height="130"/><rect x="1420" y="380" width="130" height="130"/><rect x="1550" y="510" width="130" height="130"/></g><path d="M1120 760 L1680 760" stroke="{i}" stroke-width="18"/>',
    }
    motif = motifs[profile_id].format(a=accent, i=ink)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<rect width="100%" height="100%" fill="{bg}"/>'
        f'<path d="M0 {height * 0.82} H{width}" stroke="{accent}" stroke-width="4" opacity=".55"/>'
        f'<g>{motif}</g>'
        f'<text x="{width * 0.08}" y="{height * 0.43}" fill="{ink}" font-family="{escape(profile.svg_font_family)}" font-size="{profile.svg_font_size}" font-weight="700">{title_xml}</text>'
        f'<text x="{width * 0.08}" y="{height * 0.52}" fill="{ink}" font-family="{escape(profile.svg_font_family)}" font-size="{max(18, profile.svg_font_size // 2)}">{subtitle_xml}</text>'
        f'<text x="{width * 0.08}" y="{height * 0.9}" fill="{ink}" opacity=".72" font-family="{escape(profile.svg_font_family)}" font-size="20">{escape(profile.name)} · STYLE PREVIEW</text>'
        '</svg>'
    )
    return SVGFrame(index=index, svg_content=svg, width=width, height=height)
