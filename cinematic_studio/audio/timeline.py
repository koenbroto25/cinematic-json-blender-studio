"""Compose mono/stereo PCM WAV narration clips at their original timeline positions."""
from __future__ import annotations

import hashlib
import io
import wave
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TimedAudioClip:
    start_ms: int
    wav_bytes: bytes


class AudioTimelineError(ValueError):
    pass


def wav_duration_ms(data: bytes) -> float:
    try:
        with wave.open(io.BytesIO(data), "rb") as wav:
            return wav.getnframes() / wav.getframerate() * 1000
    except (wave.Error, EOFError, ZeroDivisionError) as exc:
        raise AudioTimelineError(f"Invalid WAV: {exc}") from exc


def compose_timed_wav(clips: list[TimedAudioClip], duration_ms: int) -> bytes:
    if not clips or duration_ms <= 0:
        raise AudioTimelineError("At least one clip and a positive timeline duration are required")
    parsed = []
    params = None
    for clip in sorted(clips, key=lambda item: item.start_ms):
        if clip.start_ms < 0:
            raise AudioTimelineError("Clip start cannot be negative")
        try:
            with wave.open(io.BytesIO(clip.wav_bytes), "rb") as wav:
                current = wav.getparams()
                if current.comptype != "NONE" or current.sampwidth not in (1, 2, 3, 4):
                    raise AudioTimelineError("Only uncompressed PCM WAV is supported")
                frames = wav.readframes(wav.getnframes())
        except (wave.Error, EOFError) as exc:
            raise AudioTimelineError(f"Invalid WAV clip: {exc}") from exc
        signature = (current.nchannels, current.sampwidth, current.framerate, current.comptype, current.compname)
        if params is None:
            params = signature
        elif params != signature:
            raise AudioTimelineError("WAV clip formats differ; normalize before composition")
        parsed.append((clip.start_ms, current, frames))

    assert params is not None
    channels, sample_width, sample_rate, _, _ = params
    frame_bytes = channels * sample_width
    total_frames = (duration_ms * sample_rate + 999) // 1000
    output = bytearray(total_frames * frame_bytes)
    previous_end = 0
    for start_ms, info, frames in parsed:
        start_frame = round(start_ms * sample_rate / 1000)
        start_byte = start_frame * frame_bytes
        end_byte = start_byte + len(frames)
        if start_byte < previous_end:
            raise AudioTimelineError("Narration clips overlap on the output timeline")
        if end_byte > len(output):
            raise AudioTimelineError("Narration clip extends beyond the video timeline")
        output[start_byte:end_byte] = frames
        previous_end = end_byte
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(sample_width)
        wav.setframerate(sample_rate)
        wav.writeframes(bytes(output))
    return buffer.getvalue()


def save_timed_wav(clips: list[TimedAudioClip], duration_ms: int, output: Path) -> dict:
    data = compose_timed_wav(clips, duration_ms)
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return {
        "status": "success",
        "output": str(target),
        "duration_ms": round(wav_duration_ms(data)),
        "sha256": hashlib.sha256(data).hexdigest(),
        "approval_status": "NOT_APPROVED",
    }
