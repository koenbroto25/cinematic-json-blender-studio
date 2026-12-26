"""Approved Production JSON to deterministic SVG frame sequence.

This backend intentionally supports SVG-only shots. Mixed/3D shots fail closed
until the Blender plan adapter is selected; no visual layer is silently dropped.
"""
from __future__ import annotations

import json
import re
import hashlib
import shutil
from pathlib import Path
from typing import Any
from threading import Event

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
    cancel_event: Event | None = None,
) -> dict[str, Any]:
    """Compile, render SVG frames, encode MP4, and write provenance manifest."""
    plan = compile_production(production, require_approval=True)
    frames = build_svg_frames(plan)
    renderer = renderer or SVGRenderer()
    pipeline = pipeline or FFmpegPipeline()
    frames_dir = Path(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)
    render_result = renderer.render_sequence(frames, frames_dir, **({"cancel_event": cancel_event} if cancel_event is not None else {}))
    spec = ExportSpec(
        width=int(plan.output["width"]), height=int(plan.output["height"]),
        fps_num=int(plan.output["fps_num"]), fps_den=int(plan.output["fps_den"]),
    )
    pipeline.detect()
    video_result = pipeline.encode_sequence(
        str(frames_dir / "frame_%04d.png"), Path(output_video), spec,
        start_frame=int(plan.output["frame_start"]),
        **({"cancel_event": cancel_event} if cancel_event is not None else {}),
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



# Cross-backend production path: SVG base layer + Blender layer + SVG overlay.
def build_svg_composite_layers(plan: RenderPlan) -> tuple[list[SVGFrame], list[SVGFrame]]:
    """Build full-frame SVG base and transparent overlay frames for every timeline frame."""
    import html
    width, height = int(plan.output["width"]), int(plan.output["height"])
    first, last = int(plan.output["frame_start"]), int(plan.output["frame_end"])
    palette = [c for c in plan.palette if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c)]
    if len(palette) < 2:
        raise ProductionRenderError("Style palette must contain at least two valid hex colors")
    frame_map: dict[int, tuple[str, str, str, tuple[str, ...]]] = {}
    for scene in plan.scenes:
        for shot in scene.shots:
            if not set(shot.backends).issubset({"blender", "svg"}):
                raise ProductionRenderError(f"Shot {shot.id} contains unsupported render layers: {shot.backends}")
            start, end = max(first, shot.frame_start), min(last, shot.frame_end)
            for frame_no in range(start, end + 1):
                if frame_no in frame_map:
                    raise ProductionRenderError(f"Overlapping shot frame {frame_no}")
                frame_map[frame_no] = (scene.id, shot.id, " · ".join(shot.fact_labels), shot.backends)
    missing = [n for n in range(first, last + 1) if n not in frame_map]
    if missing:
        raise ProductionRenderError(f"Timeline has uncovered frames: {missing[:8]}")
    base_frames: list[SVGFrame] = []
    overlay_frames: list[SVGFrame] = []
    for frame_no in range(first, last + 1):
        scene_id, shot_id, facts, backends = frame_map[frame_no]
        has_blender, has_svg = "blender" in backends, "svg" in backends
        title = html.escape(plan.project_title)
        metadata = html.escape(f"{scene_id} / {shot_id}")
        fact_text = html.escape(facts)
        if has_svg and not has_blender:
            content = (
                f'<rect width="100%" height="100%" fill="{palette[0]}"/>'
                f'<text x="{width*0.08:.1f}" y="{height*0.40:.1f}" fill="{palette[1]}" font-size="64" font-family="DejaVu Sans">{title}</text>'
                f'<text x="{width*0.08:.1f}" y="{height*0.50:.1f}" fill="{palette[1]}" font-size="32" font-family="DejaVu Sans">{metadata}</text>'
                f'<text x="{width*0.08:.1f}" y="{height*0.62:.1f}" fill="{palette[2] if len(palette)>2 else palette[1]}" font-size="38" font-family="DejaVu Sans">{fact_text}</text>'
            )
        else:
            content = ""
        base_svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{content}</svg>'
        if has_blender and has_svg:
            overlay_content = (
                f'<text x="{width*0.08:.1f}" y="{height*0.82:.1f}" fill="{palette[2] if len(palette)>2 else palette[1]}" '
                f'font-size="38" font-family="DejaVu Sans">{fact_text}</text>'
            )
        else:
            overlay_content = ""
        overlay_svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{overlay_content}</svg>'
        base_frames.append(SVGFrame(index=frame_no, svg_content=base_svg, width=width, height=height))
        overlay_frames.append(SVGFrame(index=frame_no, svg_content=overlay_svg, width=width, height=height))
    return base_frames, overlay_frames



def _render_production_blender_layers(
    plan: RenderPlan,
    output_dir: Path,
    *,
    worker: Any = None,
    asset_scenes: dict[str, dict[str, Any]] | None = None,
    project_root: Path | None = None,
    cancel_event: Event | None = None,
) -> dict[str, Any]:
    """Render selected shots from verified project assets and the rest procedurally."""
    from dataclasses import replace
    from cinematic_studio.renderers.asset_scene_composer import AssetSceneComposer, AssetSceneError
    from cinematic_studio.renderers.blender_adapter import render_blender_shots

    bindings = asset_scenes or {}
    blender_shots = {
        shot.id: shot
        for scene in plan.scenes
        for shot in scene.shots
        if "blender" in shot.backends
    }
    unknown = sorted(set(bindings) - set(blender_shots))
    if unknown:
        raise ProductionRenderError(f"Asset scene bindings reference unknown Blender shots: {unknown}")
    if bindings and project_root is None:
        raise ProductionRenderError("Asset-bound production shots require a project_root with an installed asset library")

    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[dict[str, Any]] = []
    occupied: set[int] = set()
    regular_scenes = []

    for scene in plan.scenes:
        regular_shots = []
        for shot in scene.shots:
            if "blender" not in shot.backends or shot.id not in bindings:
                regular_shots.append(shot)
                continue
            asset_scene = bindings[shot.id]
            start = max(int(plan.output["frame_start"]), shot.frame_start)
            end = min(int(plan.output["frame_end"]), shot.frame_end)
            settings = asset_scene.get("render_settings", {})
            rate = asset_scene.get("frame_rate", {})
            frame_range = asset_scene.get("frame_range", {})
            if asset_scene.get("project_id") != plan.project_id:
                raise ProductionRenderError(f"Asset scene for shot {shot.id} belongs to a different project")
            if (frame_range.get("start"), frame_range.get("end")) != (start, end):
                raise ProductionRenderError(f"Asset scene frame range for shot {shot.id} must exactly match {start}-{end}")
            if (rate.get("numerator"), rate.get("denominator")) != (
                int(plan.output["fps_num"]), int(plan.output["fps_den"])
            ):
                raise ProductionRenderError(f"Asset scene frame rate for shot {shot.id} does not match Production JSON")
            if (settings.get("resolution_x"), settings.get("resolution_y")) != (
                int(plan.output["width"]), int(plan.output["height"])
            ):
                raise ProductionRenderError(f"Asset scene resolution for shot {shot.id} does not match Production JSON")
            key = hashlib.sha256(shot.id.encode("utf-8")).hexdigest()[:12]
            shot_dir = output_dir / f"asset-shot-{key}"
            try:
                composer = AssetSceneComposer(Path(project_root))
                resolved_assets = composer.resolve_assets(asset_scene)
                result = composer.render(
                    asset_scene, shot_dir, worker=worker, cancel_event=cancel_event,
                )
            except AssetSceneError as exc:
                raise ProductionRenderError(f"Asset scene render failed for shot {shot.id}: {exc}") from exc
            expected = set(range(start, end + 1))
            paths = [Path(item) for item in result.get("frames", [])]
            by_number = {}
            for path in paths:
                match = re.fullmatch(r"frame_(\d+)\.png", path.name)
                if match:
                    by_number[int(match.group(1))] = path
            if result.get("status") != "success" or set(by_number) != expected:
                raise ProductionRenderError(f"Asset scene shot {shot.id} did not produce its exact approved frame range")
            for frame_no in sorted(expected):
                source = by_number[frame_no]
                if not source.is_file() or not source.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ProductionRenderError(f"Asset scene shot {shot.id} produced an invalid PNG frame")
                target = output_dir / f"frame_{frame_no:04d}.png"
                if target.exists() or frame_no in occupied:
                    raise ProductionRenderError(f"Duplicate Blender output frame {frame_no}")
                shutil.copy2(source, target)
                occupied.add(frame_no)
            blend_file = Path(result["blend_file"])
            rendered.append({
                "scene_id": scene.id, "shot_id": shot.id, "backend": "asset-scene-composer",
                "frame_start": start, "frame_end": end, "frame_count": len(expected),
                "blend_file": str(blend_file), "blend_sha256": result.get("blend_sha256"),
                "assets": [
                    {"asset_id": item["asset_id"], "path": item["path"],
                     "sha256": hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest()}
                    for item in resolved_assets
                ],
            })
        regular_scenes.append(replace(scene, shots=tuple(regular_shots)))

    regular_plan = replace(plan, scenes=tuple(regular_scenes))
    if any("blender" in shot.backends for scene in regular_plan.scenes for shot in scene.shots):
        regular_dir = output_dir / "procedural-shots"
        result = render_blender_shots(
            regular_plan, regular_dir, worker=worker, cancel_event=cancel_event,
        )
        for frame in regular_dir.glob("frame_*.png"):
            match = re.fullmatch(r"frame_(\d+)\.png", frame.name)
            if not match:
                continue
            frame_no = int(match.group(1))
            target = output_dir / frame.name
            if frame_no in occupied or target.exists():
                raise ProductionRenderError(f"Duplicate Blender output frame {frame_no}")
            shutil.copy2(frame, target)
            occupied.add(frame_no)
        rendered.extend(result.get("shots", []))

    required = {
        frame_no
        for scene in plan.scenes
        for shot in scene.shots if "blender" in shot.backends
        for frame_no in range(
            max(int(plan.output["frame_start"]), shot.frame_start),
            min(int(plan.output["frame_end"]), shot.frame_end) + 1,
        )
    }
    if occupied != required:
        raise ProductionRenderError(
            f"Combined Blender asset/procedural coverage mismatch; missing={sorted(required - occupied)[:8]}"
        )
    return {
        "status": "success", "backend": "asset-and-procedural-blender",
        "frame_count": len(required), "frames_dir": str(output_dir),
        "shots": rendered,
    }


def render_approved_production(
    production: dict[str, Any],
    frames_dir: Path,
    output_video: Path,
    *,
    blender_worker: Any = None,
    svg_renderer: SVGRenderer | None = None,
    pipeline: FFmpegPipeline | None = None,
    audio_path: Path | None = None,
    cancel_event: Event | None = None,
    project_root: Path | None = None,
    asset_scenes: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Render approved 2D, 3D or hybrid layers, composite, encode and optionally mux approved audio."""
    from PIL import Image
    from cinematic_studio.renderers.blender_adapter import render_blender_shots
    from cinematic_studio.renderers.blender_adapter import BlenderAdapterError

    plan = compile_production(production, require_approval=True)
    if production.get("audio") is not None:
        if audio_path is None:
            raise ProductionRenderError("Production JSON contains approved audio metadata; provide --audio to mux the reviewed WAV")
        if not Path(audio_path).is_file():
            raise ProductionRenderError(f"Audio input file not found: {audio_path}")
    elif audio_path is not None:
        raise ProductionRenderError("--audio was supplied but Production JSON contains no audio section")
    base_frames, overlay_frames = build_svg_composite_layers(plan)
    width, height = int(plan.output["width"]), int(plan.output["height"])
    first, last = int(plan.output["frame_start"]), int(plan.output["frame_end"])
    frames_dir = Path(frames_dir).resolve()
    base_dir, blender_dir, overlay_dir = (
        frames_dir / "svg-base", frames_dir / "blender", frames_dir / "svg-overlay"
    )
    for directory in (base_dir, blender_dir, overlay_dir):
        directory.mkdir(parents=True, exist_ok=True)
    svg_renderer = svg_renderer or SVGRenderer()
    pipeline = pipeline or FFmpegPipeline()
    svg_base_result = svg_renderer.render_sequence(base_frames, base_dir, **({"cancel_event": cancel_event} if cancel_event is not None else {}))
    svg_overlay_result = svg_renderer.render_sequence(overlay_frames, overlay_dir, **({"cancel_event": cancel_event} if cancel_event is not None else {}))
    blender_result = _render_production_blender_layers(
        plan, blender_dir, worker=blender_worker, asset_scenes=asset_scenes,
        project_root=project_root, cancel_event=cancel_event,
    )
    transparent = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for frame_no in range(first, last + 1):
        target = blender_dir / f"frame_{frame_no:04d}.png"
        if not target.exists():
            transparent.save(target, format="PNG")
    pipeline.detect()
    spec = ExportSpec(
        width=width, height=height,
        fps_num=int(plan.output["fps_num"]), fps_den=int(plan.output["fps_den"]),
    )
    output_video = Path(output_video)
    intermediate_video = output_video.with_name(output_video.stem + ".video-only" + output_video.suffix)
    compose_result = pipeline.compose_layers(
        str(base_dir / "frame_%04d.png"),
        str(blender_dir / "frame_%04d.png"),
        str(overlay_dir / "frame_%04d.png"),
        intermediate_video, spec,
        start_frame=first, frame_count=last - first + 1,
        **({"cancel_event": cancel_event} if cancel_event is not None else {}),
    )
    audio_result = {"status": "not_requested"}
    if production.get("audio") is not None:
        if production.get("approval", {}).get("audio_approved") is not True:
            raise ProductionRenderError("Audio mux blocked: audio_approved must be true")
        audio_result = pipeline.mux_audio(intermediate_video, Path(audio_path), output_video, **({"cancel_event": cancel_event} if cancel_event is not None else {}))
    else:
        intermediate_video.replace(output_video)
        compose_result["output"] = str(output_video)
    report = {
        "status": "success", "backend": "blender-svg-composite",
        "project_id": plan.project_id, "source_hash": plan.source_hash,
        "frame_count": last - first + 1,
        "render": {"blender": blender_result, "svg_base": svg_base_result, "svg_overlay": svg_overlay_result},
        "composite": compose_result, "audio": audio_result,
        "human_visual_review": "PENDING", "human_audio_review": "APPROVED_PER_MANIFEST" if audio_result["status"] != "not_requested" else "NOT_APPLICABLE",
        "release_approval": "NOT_APPROVED",
    }
    manifest = output_video.with_suffix(".render-manifest.json")
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    report["manifest"] = str(manifest)
    return report
