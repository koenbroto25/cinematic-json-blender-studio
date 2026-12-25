"""Server-side Gemini TTS adapter, ported from CADAS Voice Studio.

Keys are passed only to the HTTP request header and are never logged.
The caller chooses a specific credential slot; quota errors never trigger key hopping.
"""
from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from .gemini_config import resolve_model, resolve_voice


class GeminiTTSError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class GeminiTTSResult:
    wav_bytes: bytes
    model: str
    voice: str
    mime_type: str


def _pcm_to_wav(pcm: bytes, sample_rate: int = 24000, channels: int = 1, bits: int = 16) -> bytes:
    import io
    import wave
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(bits // 8)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm)
    return buffer.getvalue()


class GeminiTTSClient:
    ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def __init__(self, timeout_seconds: int = 120, opener=None):
        self.timeout_seconds = timeout_seconds
        self.opener = opener

    def synthesize(
        self,
        text: str,
        api_key: str,
        *,
        model: str | None = None,
        voice: str | None = None,
        style: str | None = None,
    ) -> GeminiTTSResult:
        if not isinstance(text, str) or not text.strip():
            raise GeminiTTSError("Narration text must not be empty")
        if not api_key or not api_key.strip():
            raise GeminiTTSError("A selected Gemini API key is required")
        selected_model = resolve_model(model)
        selected_voice = resolve_voice(voice)
        speech_style = style or (
            "Warm, clear, friendly narrator. Natural moderate pace and pronunciation "
            "appropriate to the transcript language. Read the transcript verbatim; "
            "do not summarize, translate, add, or omit words."
        )
        payload = {
            "contents": [{
                "role": "user",
                "parts": [{
                    "text": text,
                    "speechMetadata": {"style": speech_style},
                }],
            }],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"voice": selected_voice}},
            },
        }
        endpoint = self.ENDPOINT.format(model=selected_model)
        request = urllib.request.Request(
            endpoint,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            open_request = self.opener or urllib.request.urlopen
            with open_request(request, timeout=self.timeout_seconds) as response:
                response_data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            # Never echo provider response bodies; diagnostics may contain sensitive data.
            try:
                exc.read(1200)
            except Exception:
                pass
            if exc.code == 429:
                message = "Selected Gemini project reached quota/rate limit. Job stopped; no credential fallback."
            else:
                message = f"Gemini TTS HTTP {exc.code}; review the local provider diagnostic securely."
            raise GeminiTTSError(message, status_code=exc.code) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise GeminiTTSError(f"Gemini TTS connection failed: {exc}") from exc
        candidates = response_data.get("candidates") or []
        content = candidates[0].get("content", {}) if candidates else {}
        parts = content.get("parts", []) if isinstance(content, dict) else []
        audio_part = next(
            (part.get("inlineData") or part.get("inline_data")
             for part in parts
             if isinstance(part, dict)
             and (part.get("inlineData") or part.get("inline_data"))),
            None,
        )
        if not audio_part or not audio_part.get("data"):
            raise GeminiTTSError("Gemini returned no audio payload; export cancelled")
        try:
            audio = base64.b64decode(audio_part["data"], validate=True)
        except (ValueError, TypeError) as exc:
            raise GeminiTTSError("Gemini returned malformed base64 audio") from exc
        mime = (audio_part.get("mimeType") or audio_part.get("mime_type") or "").lower()
        if len(audio) >= 44 and audio[:4] == b"RIFF" and audio[8:12] == b"WAVE":
            wav_data = audio
        elif "l16" in mime or "pcm" in mime:
            wav_data = _pcm_to_wav(audio)
        else:
            raise GeminiTTSError(f"Unrecognized Gemini audio format: {mime or 'unknown'}")
        return GeminiTTSResult(wav_data, selected_model, selected_voice, mime or "audio/wav")
