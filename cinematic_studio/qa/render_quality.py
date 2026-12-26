"""Technical render QA and bounded repair-task suggestions."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageStat


class VisualQAError(RuntimeError):
    pass


class RenderQualityAssurance:
    """Inspect image sequences and media metadata; never auto-approve deliverables."""

    def __init__(self, *, ffprobe: str = "ffprobe", timeout_seconds: int = 30):
        self.ffprobe = ffprobe
        self.timeout_seconds = max(1, min(timeout_seconds, 120))

    @staticmethod
    def _digest(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def inspect_frames(self, frame_paths: list[Path], *, expected_count: int,
                       expected_dimensions: tuple[int, int], contact_sheet: Path | None = None) -> dict[str, Any]:
        paths = [Path(item).resolve() for item in frame_paths]
        findings: list[dict[str, Any]] = []
        if len(paths) != expected_count:
            findings.append({"severity": "error", "code": "frame_count_mismatch",
                             "expected": expected_count, "actual": len(paths)})
        if not paths:
            return {"status": "failed", "frame_count": 0, "findings": findings, "contact_sheet": None}
        seen: dict[str, int] = {}
        thumbnails = []
        valid = 0
        for index, path in enumerate(paths):
            if not path.is_file():
                findings.append({"severity": "error", "code": "missing_frame", "frame_index": index})
                continue
            try:
                with Image.open(path) as image:
                    image.load()
                    if image.format != "PNG":
                        findings.append({"severity": "error", "code": "invalid_frame_format", "frame_index": index})
                        continue
                    if image.size != expected_dimensions:
                        findings.append({"severity": "error", "code": "frame_dimensions_mismatch",
                                         "frame_index": index, "actual": list(image.size),
                                         "expected": list(expected_dimensions)})
                    rgb = image.convert("RGB")
                    stats = ImageStat.Stat(rgb)
                    if max(stats.stddev) < 0.5:
                        findings.append({"severity": "warning", "code": "near_uniform_frame", "frame_index": index})
                    digest = self._digest(path)
                    if digest in seen:
                        findings.append({"severity": "warning", "code": "duplicate_frame",
                                         "frame_index": index, "matches_frame": seen[digest]})
                    else:
                        seen[digest] = index
                    thumbnails.append((index, rgb.copy()))
                    valid += 1
            except Exception:
                findings.append({"severity": "error", "code": "unreadable_frame", "frame_index": index})
        sheet_path = None
        if contact_sheet and thumbnails:
            sheet_path = Path(contact_sheet).resolve()
            sheet_path.parent.mkdir(parents=True, exist_ok=True)
            cell_w, cell_h, columns = 240, 150, 4
            rows = (len(thumbnails) + columns - 1) // columns
            sheet = Image.new("RGB", (columns * cell_w, rows * cell_h), "white")
            from PIL import ImageDraw
            draw = ImageDraw.Draw(sheet)
            for pos, (frame_index, thumb) in enumerate(thumbnails):
                thumb.thumbnail((cell_w - 12, cell_h - 28))
                x = (pos % columns) * cell_w + 6
                y = (pos // columns) * cell_h + 6
                sheet.paste(thumb, (x, y))
                draw.text((x, y + cell_h - 24), f"Frame {frame_index}", fill="black")
            sheet.save(sheet_path, format="PNG")
        errors = any(item["severity"] == "error" for item in findings)
        return {"status": "failed" if errors else "review_required", "frame_count": valid,
                "expected_count": expected_count, "dimensions": list(expected_dimensions),
                "findings": findings, "contact_sheet": str(sheet_path) if sheet_path else None,
                "human_approval_required": True}

    def inspect_video(self, video_path: Path, *, expected_fps: float | None = None,
                      expected_duration_seconds: float | None = None,
                      require_audio: bool = False) -> dict[str, Any]:
        path = Path(video_path).resolve()
        if not path.is_file():
            raise VisualQAError("Video file does not exist")
        command = [self.ffprobe, "-v", "error", "-show_entries",
                   "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,duration,start_time,sample_rate,channels,channel_layout,bit_rate",
                   "-of", "json", str(path)]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=self.timeout_seconds,
                                    shell=False, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise VisualQAError("ffprobe is unavailable or timed out") from exc
        if result.returncode != 0:
            raise VisualQAError("ffprobe could not inspect the video")
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise VisualQAError("ffprobe returned invalid JSON") from exc
        streams = payload.get("streams", [])
        video = next((item for item in streams if item.get("codec_type") == "video"), None)
        audio = next((item for item in streams if item.get("codec_type") == "audio"), None)
        if not video:
            raise VisualQAError("Output has no video stream")
        duration = float(payload.get("format", {}).get("duration", 0))
        findings = []
        rate = video.get("r_frame_rate", "0/1")
        try:
            numerator, denominator = rate.split("/", 1)
            fps = float(numerator) / float(denominator)
        except (ValueError, ZeroDivisionError):
            fps = 0.0
        if expected_fps is not None and abs(fps - expected_fps) > 0.01:
            findings.append({"severity": "error", "code": "fps_mismatch", "expected": expected_fps, "actual": fps})
        if expected_duration_seconds is not None and abs(duration - expected_duration_seconds) > 0.1:
            findings.append({"severity": "error", "code": "duration_mismatch",
                             "expected": expected_duration_seconds, "actual": duration})
        audio_duration = None
        audio_start = None
        if require_audio and not audio:
            findings.append({"severity": "error", "code": "audio_stream_missing"})
        if audio:
            try:
                audio_duration = float(audio.get("duration")) if audio.get("duration") is not None else None
                audio_start = float(audio.get("start_time")) if audio.get("start_time") is not None else 0.0
            except (TypeError, ValueError):
                findings.append({"severity": "warning", "code": "audio_timing_metadata_unavailable"})
            video_duration = float(video.get("duration", duration) or duration)
            video_start = float(video.get("start_time", 0.0) or 0.0)
            if audio_duration is not None and abs(audio_duration - video_duration) > 0.15:
                findings.append({"severity": "error", "code": "audio_duration_mismatch",
                                 "video_duration_seconds": video_duration,
                                 "audio_duration_seconds": audio_duration})
            if audio_start is not None and abs(audio_start - video_start) > 0.05:
                findings.append({"severity": "error", "code": "audio_start_offset",
                                 "video_start_seconds": video_start, "audio_start_seconds": audio_start})
        audio_info = None if not audio else {
            "codec": audio.get("codec_name"),
            "sample_rate": audio.get("sample_rate"),
            "channels": audio.get("channels"),
            "channel_layout": audio.get("channel_layout"),
            "duration_seconds": audio_duration,
            "start_seconds": audio_start,
        }
        return {"status": "failed" if any(item["severity"] == "error" for item in findings) else "review_required",
                "duration_seconds": duration, "fps": fps, "video_codec": video.get("codec_name"),
                "width": video.get("width"), "height": video.get("height"),
                "audio_codec": audio.get("codec_name") if audio else None, "audio": audio_info,
                "findings": findings, "human_approval_required": True}

    @staticmethod
    def repair_tasks(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Map QA findings to bounded specialist tasks; no repairs are applied."""
        routes = {
            "frame_count_mismatch": ("blender_engineer", "blender_implementation"),
            "frame_dimensions_mismatch": ("blender_engineer", "blender_implementation"),
            "missing_frame": ("blender_engineer", "blender_implementation"),
            "unreadable_frame": ("blender_engineer", "blender_implementation"),
            "near_uniform_frame": ("scene_composer", "scene_composition"),
            "duplicate_frame": ("animation_camera_director", "animation_design"),
            "fps_mismatch": ("python_engineer", "python_implementation"),
            "duration_mismatch": ("python_engineer", "python_implementation"),
            "audio_stream_missing": ("narration_editorial", "storyboard"),
            "audio_duration_mismatch": ("narration_editorial", "storyboard"),
            "audio_start_offset": ("narration_editorial", "storyboard"),
        }
        tasks = []
        for index, finding in enumerate(findings, start=1):
            route = routes.get(finding.get("code"))
            if not route:
                continue
            agent, task_type = route
            tasks.append({"task_id": f"qa-repair-{index}", "assigned_agent_id": agent,
                          "task_type": task_type, "objective": "Investigate and propose a bounded repair for QA finding: "
                          + json.dumps(finding, sort_keys=True),
                          "requires_retest": True, "auto_applied": False})
        return tasks
