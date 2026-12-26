"""Blender worker — W3.

Trusted background worker for Blender 3D rendering. Uses declarative job manifest,
allowlisted operations only. No arbitrary code execution from user input.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from cinematic_studio.core.process import run_bounded
from threading import Event
from typing import Any

BLENDER_DEFAULT = (
    "D:\\cinematic-json-blender-studio\\downloads\\blender-extracted"
    "\\blender-5.2.5-windows-x64\\blender.exe"
)


class BlenderError(Exception):
    pass


@dataclass
class BlenderJob:
    engine: str = "BLENDER_EEVEE"
    resolution_x: int = 1920
    resolution_y: int = 1080
    fps: int = 24
    fps_base: int = 1
    frame_start: int = 0
    frame_end: int = 23
    output_dir: Path | None = None
    samples: int = 64
    device: str = "CPU"

    def to_dict(self) -> dict[str, Any]:
        return {
            "engine": self.engine,
            "resolution_x": self.resolution_x,
            "resolution_y": self.resolution_y,
            "fps": self.fps,
            "fps_base": self.fps_base,
            "frame_start": self.frame_start,
            "frame_end": self.frame_end,
            "samples": self.samples,
            "device": self.device,
        }


class BlenderWorker:
    """Detects Blender, validates job manifest, renders image sequences."""

    def __init__(self, blender_path: str | None = None, max_retries: int = 2):
        self.blender_path = blender_path or os.environ.get("BLENDER_PATH") or shutil.which("blender") or BLENDER_DEFAULT
        self.max_retries = max_retries
        self._verified = False
        self._last_progress: dict[str, Any] | None = None

    def detect(self) -> dict[str, Any]:
        """Detect Blender version and capabilities."""
        try:
            result = run_bounded(
                [self.blender_path, "--version"],
                capture_output=True, text=True, timeout=30,
            )
        except subprocess.TimeoutExpired as exc:
            raise BlenderError("Blender version probe exceeded the 30-second limit") from exc
        if result.returncode != 0:
            raise BlenderError(f"Blender not found or not executable: {self.blender_path}")
        version_line = result.stdout.splitlines()[0]
        # e.g. "Blender 5.2.5 LTS"
        parts = version_line.split()
        version = parts[1] if len(parts) > 1 else "unknown"
        self._verified = True
        return {
            "path": self.blender_path,
            "version": version,
            "background_mode": True,
            "python_api": True,
        }

    def verify_bpy(self) -> bool:
        """Verify Blender Python API (bpy) is accessible."""
        if not self._verified:
            self.detect()
        try:
            result = run_bounded(
                [self.blender_path, "--background", "--python", "-c", "import bpy"],
                capture_output=True, text=True, timeout=60,
            )
        except subprocess.TimeoutExpired as exc:
            raise BlenderError("Blender Python API probe exceeded the 60-second limit") from exc
        return result.returncode == 0

    @staticmethod
    def _inject_job_values(scene_script: str, job: BlenderJob, output_dir: Path | str) -> str:
        """Substitute only typed job values; filesystem paths are JSON/Python-escaped."""
        script = scene_script.replace("__OUTPUT_DIR__", json.dumps(str(output_dir)))
        script = script.replace("__FRAME_START__", str(int(job.frame_start)))
        script = script.replace("__FRAME_END__", str(int(job.frame_end)))
        script = script.replace("__RES_X__", str(int(job.resolution_x)))
        script = script.replace("__RES_Y__", str(int(job.resolution_y)))
        script = script.replace("__FPS__", str(int(job.fps)))
        script = script.replace("__FPS_BASE__", str(int(job.fps_base)))
        script = script.replace("__ENGINE__", json.dumps(str(job.engine)))
        return script

    def render(
        self,
        job: BlenderJob,
        scene_script: str,
        output_dir: Path,
        *,
        cancel_event: Event | None = None,
    ) -> dict[str, Any]:
        """Render a Blender scene using a declarative Python script.

        scene_script: trusted Python code that creates the Blender scene.
        No user/AI code is executed directly — only allowlisted scene operations.
        Retries up to max_retries on transient failures.
        """
        if not self._verified:
            self.detect()

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        if any(output_dir.iterdir()):
            raise BlenderError("Blender output directory must be empty to prevent stale-frame acceptance")

        script = self._inject_job_values(scene_script, job, output_dir)

        last_error: str | None = None
        for attempt in range(self.max_retries + 1):
            self._last_progress = {
                "attempt": attempt + 1,
                "max_attempts": self.max_retries + 1,
                "status": "rendering",
            }
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".py", delete=False, encoding="utf-8"
            ) as f:
                f.write(script)
                script_path = Path(f.name)

            try:
                result = run_bounded(
                    [
                        self.blender_path,
                        "--background",
                        "--python",
                        str(script_path),
                    ],
                    capture_output=True, text=True, timeout=3600,
                    **({"cancel_event": cancel_event} if cancel_event is not None else {}),
                )
                if result.returncode != 0:
                    last_error = result.stderr
                    self._last_progress["status"] = f"attempt_{attempt + 1}_failed"
                    for stale_frame in output_dir.glob("*.png"):
                        stale_frame.unlink(missing_ok=True)
                    continue

                png_files = sorted(output_dir.glob("*.png"))
                expected_frames = job.frame_end - job.frame_start + 1
                invalid_frames = [
                    path for path in png_files
                    if not path.is_file() or not path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
                ]
                if len(png_files) != expected_frames or invalid_frames:
                    last_error = (
                        f"Frame verification failed: expected {expected_frames}, "
                        f"found {len(png_files)}, invalid={len(invalid_frames)}; "
                        f"output_entries={[item.name for item in output_dir.iterdir()]}; "
                        f"stdout={result.stdout[-4000:]}; stderr={result.stderr[-4000:]}"
                    )
                    self._last_progress["status"] = f"attempt_{attempt + 1}_frame_validation_failed"
                    for stale_frame in png_files:
                        stale_frame.unlink(missing_ok=True)
                    continue

                self._last_progress = {
                    "attempt": attempt + 1,
                    "max_attempts": self.max_retries + 1,
                    "status": "success",
                    "frame_count": len(png_files),
                }
                return {
                    "status": "success",
                    "engine": job.engine,
                    "resolution": f"{job.resolution_x}x{job.resolution_y}",
                    "fps": f"{job.fps}/{job.fps_base}",
                    "frame_start": job.frame_start,
                    "frame_end": job.frame_end,
                    "frame_count": len(png_files),
                    "frames": [str(p) for p in png_files],
                    "output_dir": str(output_dir),
                    "retries": attempt,
                }
            finally:
                script_path.unlink(missing_ok=True)

        raise BlenderError(
            f"Blender render failed after {self.max_retries + 1} attempts: {last_error}"
        )

    def get_last_progress(self) -> dict[str, Any] | None:
        """Return progress info from the last render attempt."""
        return self._last_progress
