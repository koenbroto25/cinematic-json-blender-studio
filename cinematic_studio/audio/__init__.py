"""Narration and audio production adapters."""
from .narration import NarrationError, PiperNarrator, NarrationRequest
from .gemini_config import (
    GEMINI_TTS_MODELS, GEMINI_TTS_VOICES, ApiKeyEntry, DuplicateKeySlot,
    inspect_api_keys, get_api_keys, resolve_model, resolve_voice,
)
from .gemini_tts import GeminiTTSClient, GeminiTTSError, GeminiTTSResult
from .srt import SRTCue, SRTGroup, parse_srt, group_srt_cues
from .timeline import TimedAudioClip, AudioTimelineError, compose_timed_wav, wav_duration_ms

__all__ = [
    "NarrationError", "PiperNarrator", "NarrationRequest",
    "GEMINI_TTS_MODELS", "GEMINI_TTS_VOICES", "ApiKeyEntry", "DuplicateKeySlot",
    "inspect_api_keys", "get_api_keys", "resolve_model", "resolve_voice",
    "GeminiTTSClient", "GeminiTTSError", "GeminiTTSResult",
    "SRTCue", "SRTGroup", "parse_srt", "group_srt_cues",
    "TimedAudioClip", "AudioTimelineError", "compose_timed_wav", "wav_duration_ms",
]
