"""Offline neural narration using a locally installed Piper TTS runtime.

No model download, network request, or external upload is performed here.
The operator supplies a Piper executable and a locally obtained voice model.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class NarrationError(RuntimeError):
    """Raised when local narration generation or verification fails."""


@dataclass(frozen=True)
class NarrationRequest:
    text: str
    voice_id: str
    language: str
    model_path: Path
    output_path: Path
    def __post_init__(self) -> None:
        if not self.text.strip():
            raise NarrationError("Narration text must not be empty")
        if not self.voice_id.strip() or not self.language.strip():
            raise NarrationError("Voice ID and language are required")


class PiperNarrator:
    """Generate speech from an approved script with a local Piper model."""

    def __init__(self, executable: str = "piper") -> None:
        self.executable = executable

    def detect(self) -> dict[str, Any]:
        resolved = shutil.which(self.executable)
        if not resolved:
            raise NarrationError(f"Piper executable not found: {self.executable}")
        result = subprocess.run([resolved, "--help"], capture_output=True, text=True, timeout=15)
        if result.returncode not in {0, 1}:
            raise NarrationError(f"Piper runtime check failed: {result.stderr.strip()}")
        return {"available": True, "executable": resolved, "engine": "Piper local neural TTS"}

    def synthesize(self, request: NarrationRequest) -> dict[str, Any]:
        model = Path(request.model_path).expanduser().resolve()
        output = Path(request.output_path).expanduser().resolve()
        if not model.is_file() or model.suffix.lower() != ".onnx":
            raise NarrationError("A local Piper .onnx voice model file is required")
        model_config = Path(str(model) + ".json")
        if not model_config.is_file():
            raise NarrationError("The Piper .onnx.json voice configuration sidecar is required")
        try:
            config_data = json.loads(model_config.read_text(encoding="utf-8"))
            model_sample_rate = int(config_data["audio"]["sample_rate"])
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise NarrationError(f"Invalid Piper voice configuration sidecar: {exc}") from exc
        if model_sample_rate < 8000 or model_sample_rate > 96000:
            raise NarrationError("Piper voice configuration has an unsupported sample rate")
        if not output.parent.exists():
            output.parent.mkdir(parents=True, exist_ok=True)
        executable = shutil.which(self.executable)
        if not executable:
            raise NarrationError(f"Piper executable not found: {self.executable}")
        command = [executable, "--model", str(model), "--output_file", str(output)]
        result = subprocess.run(command, input=request.text, capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            raise NarrationError(f"Piper synthesis failed: {result.stderr.strip()}")
        if not output.is_file():
            raise NarrationError("Piper completed without creating the requested WAV file")
        try:
            with wave.open(str(output), "rb") as wav:
                metadata = {
                    "channels": wav.getnchannels(),
                    "sample_rate": wav.getframerate(),
                    "sample_width_bytes": wav.getsampwidth(),
                    "frames": wav.getnframes(),
                    "duration_seconds": round(wav.getnframes() / wav.getframerate(), 3),
                }
        except (wave.Error, EOFError) as exc:
            raise NarrationError(f"Generated narration is not a valid WAV: {exc}") from exc
        if metadata["channels"] not in {1, 2} or metadata["frames"] <= 0:
            raise NarrationError("Generated narration has invalid audio stream properties")
        digest = hashlib.sha256(output.read_bytes()).hexdigest()
        return {
            "status": "success",
            "engine": "Piper local neural TTS",
            "voice_id": request.voice_id,
            "language": request.language,
            "text_sha256": hashlib.sha256(request.text.encode("utf-8")).hexdigest(),
            "audio_sha256": digest,
            "model_sha256": hashlib.sha256(model.read_bytes()).hexdigest(),
            "model_config_sha256": hashlib.sha256(model_config.read_bytes()).hexdigest(),
            "model_sample_rate": model_sample_rate,
            "output_path": str(output),
            "audio": metadata,
            "approval_status": "NOT_APPROVED",
        }

    @staticmethod
    def write_manifest(result: dict[str, Any], path: Path) -> Path:
        if result.get("status") != "success" or result.get("approval_status") != "NOT_APPROVED":
            raise NarrationError("Only generated, unapproved narration results can be recorded")
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return target
