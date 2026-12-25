"""Approved Production JSON to deterministic SVG frame sequence.

This backend intentionally supports SVG-only shots. Mixed/3D shots fail closed
until the Blender plan adapter is selected; no visual layer is silently dropped.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from cinematic_studio.renderers.compiler import RenderPlan, compile_production
from cinematic_studio.renderers.svg_renderer import SVGFrame, SVGRenderer
from cinematic_studio.ffmpeg import ExportSpec, FFmpegPipeline


class ProductionRenderError(ValueError):
    pass


def build_svg_frames(plan: RenderPlan) -> list[SVGFrame]:
    """Create one deterministic SVG frame for each approved timeline frame."""
    if not plan.approval.get("facts_approved") or not plan.approval.get("storyboard_approved"):
        raise ProductionRenderError("Render plan is missing required human approvals")
    width = int(plan.output.get("width", 1920))
    height = int(plan.output.get("height", 1080))
    first = int(plan.output.get("frame_start", 0))
    last = int(plan.output.get("frame_end", -1))
    if not (16 <= width <= 16384 and 16 <= height <= 16384 and first >= 0 and last >= first):
        raise ProductionRenderError("Invalid output dimensions or frame range")
    palette = [c for c in plan.palette if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c)]
    if len(palette) < 2:
        raise ProductionRenderError("Style palette must contain at least two valid hex colors")
    frame_content: dict[int, tuple[str, str, str]] = {}
    for scene in plan.scenes:
        for shot in scene.shots:
            if shot.backends != ("svg",):
                raise ProductionRenderError(
                    f"Shot {shot.id} requires {shot.backends}; SVG-only backend refuses mixed/3D layers"
                )
            start, end = max(first, shot.frame_start), min(last, shot.frame_end)
            if end < start:
                continue
            labels = " · ".join(shot.fact_labels)
            for frame_no in range(start, end + 1):
                if frame_no in frame_content:
                    raise ProductionRenderError(f"Overlapping shot frame {frame_no}")
                frame_content[frame_no] = (scene.id, shot.id, labels)
    missing = [n for n in range(first, last + 1) if n not in frame_content]
    if missing:
        raise ProductionRenderError(f"Timeline has uncovered frames: {missing[:8]}")
    frames: list[SVGFrame] = []
    for n in range(first, last + 1):
        scene_id, shot_id, labels = frame_content[n]
        lines = [plan.project_title, f"{scene_id} / {shot_id}"]
        if labels:
            lines.append(labels)
        escaped = [__import__("html").escape(line) for line in lines]
        y = [height * 0.40, height * 0.50, height * 0.62]
        texts = "".join(
            f'<text x="{width * 0.08:.1f}" y="{y[i]:.1f}" fill="{palette[1]}" '
            f'font-family="DejaVu Sans" font-size="{max(18, min(64, height // 18)) if i == 0 else max(16, min(40, height // 30))}" '
            f'font-weight="{"700" if i == 0 else "400"}">{escaped[i]}</text>'
            for i in range(len(escaped))
        )
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            f'<rect width="100%" height="100%" fill="{palette[0]}"/>'
            f'<rect x="{width * 0.08:.1f}" y="{height * 0.72:.1f}" width="{width * 0.84:.1f}" height="4" fill="{palette[2] if len(palette) > 2 else palette[1]}"/>'
            f'{texts}</svg>'
        )
        frames.append(SVGFrame(index=n, svg_content=svg, width=width, height=height))
    return frames


def render_approved_svg_production(
    production: dict[str, Any],
    frames_dir: Path,
    output_video: Path,
    *,
    renderer: SVGRenderer | None = None,
    pipeline: FFmpegPipeline | None = None,
) -> dict[str, Any]:
    """Compile, render SVG frames, encode MP4, and write provenance manifest."""
    plan = compile_production(production, require_approval=True)
    frames = build_svg_frames(plan)
    renderer = renderer or SVGRenderer()
    pipeline = pipeline or FFmpegPipeline()
    frames_dir = Path(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)
    render_result = renderer.render_sequence(frames, frames_dir)
    spec = ExportSpec(
        width=int(plan.output["width"]), height=int(plan.output["height"]),
        fps_num=int(plan.output["fps_num"]), fps_den=int(plan.output["fps_den"]),
    )
    pipeline.detect()
    video_result = pipeline.encode_sequence(
        str(frames_dir / "frame_%04d.png"), Path(output_video), spec,
        start_frame=int(plan.output["frame_start"]),
    )
    report = {
        "status": "success",
        "backend": "svg-only",
        "project_id": plan.project_id,
        "source_hash": plan.source_hash,
        "frame_count": len(frames),
        "render": render_result,
        "video": video_result,
        "audio_status": "NOT_MUXED",
        "human_visual_review": "PENDING",
        "release_approval": "NOT_APPROVED",
    }
    manifest_path = Path(output_video).with_suffix(".render-manifest.json")
    manifest_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    report["manifest"] = str(manifest_path)
    return report
