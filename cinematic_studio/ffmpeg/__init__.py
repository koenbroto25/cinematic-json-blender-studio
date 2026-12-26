"""FFmpeg modules — W6 FFmpeg Export Pipeline.

Intermediate sequence management, compositing, audio muxing,
encoding presets, MP4 export, output metadata verification.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from cinematic_studio.core.process import run_bounded
from typing import Any
from threading import Event


class FFmpegError(Exception):
    pass


@dataclass
class ExportSpec:
    width: int = 1920
    height: int = 1080
    fps_num: int = 24
    fps_den: int = 1
    codec: str = "libx264"
    pix_fmt: str = "yuv420p"
    crf: int = 18
    preset: str = "medium"
    faststart: bool = True
    audio_codec: str | None = None
    audio_bitrate: str = "128k"

    @classmethod
    def preview(cls) -> "ExportSpec":
        """Preview quality: faster encode, lower resolution-friendly."""
        return cls(crf=28, preset="fast")

    @classmethod
    def final(cls) -> "ExportSpec":
        """Final quality: high fidelity, slower encode."""
        return cls(crf=18, preset="medium")

    def to_dict(self) -> dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "fps_num": self.fps_num,
            "fps_den": self.fps_den,
            "codec": self.codec,
            "pix_fmt": self.pix_fmt,
            "crf": self.crf,
            "preset": self.preset,
            "faststart": self.faststart,
            "audio_codec": self.audio_codec,
            "audio_bitrate": self.audio_bitrate,
        }


class FFmpegPipeline:
    """Encodes image sequences to final MP4 via FFmpeg."""

    def __init__(self):
        self._checked = False
        self._ffmpeg_executable: str | None = None
        self._ffprobe_executable: str | None = None

    def _binary(self, name: str) -> str:
        """Resolve once so detection and later invocations use the same executable."""
        cached = self._ffmpeg_executable if name == "ffmpeg" else self._ffprobe_executable
        if cached:
            return cached
        resolved = shutil.which(name)
        return resolved or name

    def detect(self) -> dict[str, Any]:
        ffmpeg_path = shutil.which("ffmpeg")
        ffprobe_path = shutil.which("ffprobe")
        if not ffmpeg_path:
            raise FFmpegError("Required executable not found: ffmpeg")
        if not ffprobe_path:
            raise FFmpegError("Required executable not found: ffprobe")
        try:
            result = run_bounded(
                [ffmpeg_path, "-version"], capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired as exc:
            raise FFmpegError("FFmpeg version probe exceeded the 30-second limit") from exc
        if result.returncode != 0 or not result.stdout.strip():
            raise FFmpegError(f"FFmpeg executable failed its version probe: {ffmpeg_path}")
        try:
            probe_version = run_bounded(
                [ffprobe_path, "-version"], capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired as exc:
            raise FFmpegError("FFprobe version probe exceeded the 30-second limit") from exc
        if probe_version.returncode != 0 or not probe_version.stdout.strip():
            raise FFmpegError(f"FFprobe executable failed its version probe: {ffprobe_path}")
        self._ffmpeg_executable = ffmpeg_path
        self._ffprobe_executable = ffprobe_path
        self._checked = True
        return {
            "ffmpeg": result.stdout.splitlines()[0],
            "ffmpeg_path": ffmpeg_path,
            "ffprobe_path": ffprobe_path,
            "ffprobe_available": True,
        }

    def encode_sequence(
        self, input_pattern: str, output_path: Path, spec: ExportSpec, start_frame: int = 0,
        *, cancel_event: Event | None = None,
    ) -> dict[str, Any]:
        """Encode a numbered PNG sequence to MP4 and verify the output exists."""
        if spec.width < 16 or spec.height < 16 or spec.fps_num < 1 or spec.fps_den < 1:
            raise FFmpegError("Invalid output dimensions or frame rate")
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            self._binary("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
            "-framerate", f"{spec.fps_num}/{spec.fps_den}",
            "-start_number", str(start_frame), "-i", input_pattern,
            "-vf", f"scale={spec.width}:{spec.height}:force_original_aspect_ratio=decrease,pad={spec.width}:{spec.height}:(ow-iw)/2:(oh-ih)/2",
            "-c:v", spec.codec, "-pix_fmt", spec.pix_fmt,
            "-crf", str(spec.crf), "-preset", spec.preset,
        ]
        if spec.faststart:
            cmd += ["-movflags", "+faststart"]
        cmd.append(str(output_path))
        result = run_bounded(cmd, capture_output=True, text=True, timeout=7200, **({"cancel_event": cancel_event} if cancel_event is not None else {}))
        if result.returncode != 0:
            raise FFmpegError(f"FFmpeg encode failed: {result.stderr}")
        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise FFmpegError("FFmpeg reported success but output file is missing or empty")
        return {
            "status": "success", "output": str(output_path), "spec": spec.to_dict(),
            "output_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        }

    def compose_layers(
        self,
        base_pattern: str,
        blender_pattern: str,
        overlay_pattern: str,
        output_path: Path,
        spec: ExportSpec,
        start_frame: int,
        frame_count: int,
        *, cancel_event: Event | None = None,
    ) -> dict[str, Any]:
        """Composite transparent SVG base, Blender RGBA and SVG overlay sequences."""
        if frame_count < 1 or start_frame < 0:
            raise FFmpegError("Invalid composite frame range")
        if spec.width < 16 or spec.height < 16 or spec.fps_num < 1 or spec.fps_den < 1:
            raise FFmpegError("Invalid composite dimensions or frame rate")
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        command = [
            self._binary("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
            "-framerate", f"{spec.fps_num}/{spec.fps_den}", "-start_number", str(start_frame), "-i", base_pattern,
            "-framerate", f"{spec.fps_num}/{spec.fps_den}", "-start_number", str(start_frame), "-i", blender_pattern,
            "-framerate", f"{spec.fps_num}/{spec.fps_den}", "-start_number", str(start_frame), "-i", overlay_pattern,
            "-filter_complex",
            "[0:v][1:v]overlay=shortest=1:format=auto[mid];[mid][2:v]overlay=shortest=1:format=auto,format=yuv420p[v]",
            "-map", "[v]", "-frames:v", str(frame_count),
            "-c:v", spec.codec, "-pix_fmt", spec.pix_fmt, "-crf", str(spec.crf), "-preset", spec.preset,
        ]
        if spec.faststart:
            command += ["-movflags", "+faststart"]
        command.append(str(output_path))
        result = run_bounded(command, capture_output=True, text=True, timeout=7200, **({"cancel_event": cancel_event} if cancel_event is not None else {}))
        if result.returncode != 0:
            raise FFmpegError(f"FFmpeg layered composition failed: {result.stderr}")
        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise FFmpegError("FFmpeg layered composition produced no output")
        return {
            "status": "success", "output": str(output_path), "frame_count": frame_count,
            "spec": spec.to_dict(),
            "output_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        }

    def compose_overlay(
        self,
        background: Path,
        overlay_seq: str,
        output_path: Path,
        spec: ExportSpec,
        frame_count: int,
    ) -> dict[str, Any]:
        """Composite overlay sequence over background, encode to MP4."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            self._binary("ffmpeg"), "-hide_banner", "-loglevel", "error",
            "-loop", "1", "-framerate", f"{spec.fps_num}/{spec.fps_den}",
            "-i", str(background),
            "-framerate", f"{spec.fps_num}/{spec.fps_den}",
            "-i", overlay_seq,
            "-filter_complex",
            "[0:v][1:v]overlay=shortest=1:format=auto,format=yuv420p[v]",
            "-map", "[v]",
            "-frames:v", str(frame_count),
            "-c:v", spec.codec,
            "-pix_fmt", spec.pix_fmt,
            "-crf", str(spec.crf),
            "-preset", spec.preset,
        ]
        if spec.faststart:
            cmd += ["-movflags", "+faststart"]
        cmd += [str(output_path), "-y"]

        result = run_bounded(cmd, capture_output=True, text=True, timeout=7200)
        if result.returncode != 0:
            raise FFmpegError(f"FFmpeg compose failed: {result.stderr}")

        return {
            "status": "success",
            "output": str(output_path),
            "frame_count": frame_count,
            "spec": spec.to_dict(),
        }

    def mux_audio(
        self,
        video_path: Path,
        audio_path: Path,
        output_path: Path,
        *, cancel_event: Event | None = None,
    ) -> dict[str, Any]:
        """Mux audio track into video."""
        video_path = Path(video_path)
        audio_path = Path(audio_path)
        if not video_path.is_file() or not audio_path.is_file():
            raise FFmpegError("Both video and audio inputs must exist before muxing")
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            self._binary("ffmpeg"), "-hide_banner", "-loglevel", "error",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            "-y", str(output_path),
        ]
        result = run_bounded(cmd, capture_output=True, text=True, timeout=7200, **({"cancel_event": cancel_event} if cancel_event is not None else {}))
        if result.returncode != 0:
            raise FFmpegError(f"FFmpeg audio mux failed: {result.stderr}")
        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise FFmpegError("FFmpeg audio mux produced no output")
        info = self.probe(output_path)
        stream_types = {stream.get("codec_type") for stream in info.get("streams", [])}
        if not {"video", "audio"}.issubset(stream_types):
            raise FFmpegError("Muxed output must contain both video and audio streams")
        return {
            "status": "success", "output": str(output_path),
            "output_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
            "streams": sorted(stream_types),
        }

    def mix_audio_tracks(
        self,
        narration_paths: list[Path],
        music_paths: list[Path],
        output_path: Path,
        sample_rate: int = 48000,
        narration_gain_db: float = 0.0,
        music_gain_db: float = -18.0,
    ) -> dict[str, Any]:
        """Mix narration and optional music, ducking music under narration."""
        if not narration_paths:
            raise FFmpegError("At least one narration track is required")
        if sample_rate not in {44100, 48000}:
            raise FFmpegError("Audio mix sample rate must be 44100 or 48000 Hz")
        all_inputs = [Path(path).resolve() for path in narration_paths + music_paths]
        missing = [str(path) for path in all_inputs if not path.is_file()]
        if missing:
            raise FFmpegError(f"Audio input file(s) not found: {missing}")
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        command = [self._binary("ffmpeg"), "-hide_banner", "-loglevel", "error"]
        for path in all_inputs:
            command += ["-i", str(path)]
        filters: list[str] = []
        narration_labels: list[str] = []
        music_labels: list[str] = []
        narration_gain = 10 ** (narration_gain_db / 20)
        music_gain = 10 ** (music_gain_db / 20)
        for index in range(len(narration_paths)):
            label = f"n{index}"
            filters.append(f"[{index}:a]volume={narration_gain:.6f}[{label}]")
            narration_labels.append(f"[{label}]")
        filters.append("".join(narration_labels) + f"amix=inputs={len(narration_labels)}:duration=longest:normalize=0[voice]")
        if music_paths:
            for offset in range(len(music_paths)):
                index = len(narration_paths) + offset
                label = f"m{offset}"
                filters.append(f"[{index}:a]volume={music_gain:.6f}[{label}]")
                music_labels.append(f"[{label}]")
            filters.append("".join(music_labels) + f"amix=inputs={len(music_labels)}:duration=longest:normalize=0[music]")
            filters.append("[music][voice]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[ducked]")
            filters.append("[voice][ducked]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[out]")
        else:
            filters.append("[voice]alimiter=limit=0.95[out]")
        command += ["-filter_complex", ";".join(filters), "-map", "[out]", "-ar", str(sample_rate), "-c:a", "aac", "-b:a", "192k", str(output_path), "-y"]
        result = run_bounded(command, capture_output=True, text=True, timeout=7200)
        if result.returncode != 0:
            raise FFmpegError(f"FFmpeg audio mix failed: {result.stderr}")
        if not output_path.is_file():
            raise FFmpegError("FFmpeg reported success but did not create mixed audio")
        return {
            "status": "success", "output": str(output_path),
            "narration_tracks": len(narration_paths), "music_tracks": len(music_paths),
            "music_ducking": bool(music_paths), "sample_rate": sample_rate,
            "output_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        }

    def measure_loudness(
        self,
        path: Path,
        target_lufs: float = -16.0,
        true_peak_limit_dbtp: float = -1.0,
        loudness_range: float = 11.0,
    ) -> dict[str, Any]:
        """Measure integrated loudness and true peak with FFmpeg loudnorm analysis.

        This is an analysis pass only; it does not normalize or approve the asset.
        """
        source = Path(path)
        if not source.is_file():
            raise FFmpegError(f"Audio file not found: {source}")
        if not (-30.0 <= target_lufs <= -10.0):
            raise FFmpegError("Target loudness must be between -30 and -10 LUFS")
        if not (-6.0 <= true_peak_limit_dbtp <= 0.0):
            raise FFmpegError("True-peak limit must be between -6 and 0 dBTP")
        if not (1.0 <= loudness_range <= 20.0):
            raise FFmpegError("Loudness range must be between 1 and 20 LU")
        command = [
            self._binary("ffmpeg"), "-hide_banner", "-nostats", "-i", str(source),
            "-af", f"loudnorm=I={target_lufs}:TP={true_peak_limit_dbtp}:LRA={loudness_range}:print_format=json",
            "-f", "null", "-"
        ]
        result = run_bounded(command, capture_output=True, text=True, timeout=7200)
        if result.returncode != 0:
            raise FFmpegError(f"FFmpeg loudness analysis failed: {result.stderr}")
        stderr = result.stderr or ""
        start = stderr.rfind("{")
        end = stderr.rfind("}")
        if start < 0 or end < start:
            raise FFmpegError("FFmpeg loudness analysis returned no measurement JSON")
        try:
            measured = json.loads(stderr[start:end + 1])
            integrated = float(measured["input_i"])
            true_peak = float(measured["input_tp"])
            measured_lra = float(measured["input_lra"])
            measured_thresh = float(measured["input_thresh"])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise FFmpegError("FFmpeg loudness measurement JSON is incomplete or invalid") from exc
        return {
            "status": "measured",
            "path": str(source),
            "integrated_lufs": integrated,
            "true_peak_dbtp": true_peak,
            "loudness_range_lu": measured_lra,
            "input_threshold_db": measured_thresh,
            "target_lufs": target_lufs,
            "true_peak_limit_dbtp": true_peak_limit_dbtp,
            "within_target": integrated <= target_lufs + 1.0 and true_peak <= true_peak_limit_dbtp,
            "approval_status": "NOT_APPROVED",
        }

    def probe(self, path: Path) -> dict[str, Any]:
        """Run ffprobe and return stream/format info."""
        probe_result = run_bounded(
            [
                self._binary("ffprobe"), "-v", "error",
                "-show_format", "-show_streams",
                "-of", "json", str(path),
            ],
            text=True,
            timeout=60,
        )
        if probe_result.returncode != 0:
            raise FFmpegError(f"ffprobe failed: {probe_result.stderr}")
        return json.loads(probe_result.stdout)

    def validate_output(
        self,
        path: Path,
        expected_width: int,
        expected_height: int,
        expected_fps_num: int,
        expected_fps_den: int,
        expected_frames: int,
    ) -> dict[str, Any]:
        """Validate encoded output matches expected parameters."""
        info = self.probe(path)
        video_streams = [
            s for s in info.get("streams", [])
            if s.get("codec_type") == "video"
        ]
        if not video_streams:
            raise FFmpegError("No video stream found")
        stream = video_streams[0]
        errors: list[str] = []
        if stream.get("width") != expected_width:
            errors.append(f"Width mismatch: {stream.get('width')} != {expected_width}")
        if stream.get("height") != expected_height:
            errors.append(f"Height mismatch: {stream.get('height')} != {expected_height}")
        if stream.get("r_frame_rate") != f"{expected_fps_num}/{expected_fps_den}":
            errors.append(
                f"FPS mismatch: {stream.get('r_frame_rate')} != {expected_fps_num}/{expected_fps_den}"
            )
        if int(stream.get("nb_frames", 0)) != expected_frames:
            errors.append(
                f"Frame count mismatch: {stream.get('nb_frames')} != {expected_frames}"
            )
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "stream": stream,
            "format": info.get("format", {}),
        }
