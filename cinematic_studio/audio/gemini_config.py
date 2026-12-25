"""Gemini TTS configuration adapted from saintmi/cadas-voice-studio.

Credentials are read only from local/server environment. Never print or serialize key values.
"""
from __future__ import annotations

import json
import os
import re
import secrets
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class ApiKeyEntry:
    slot: int
    key: str


@dataclass(frozen=True)
class DuplicateKeySlot:
    slot: int
    duplicate_of: int


GEMINI_TTS_MODELS = (
    {"id": "gemini-3.8-flash-lite-tts", "label": "Gemini 3.8 Flash-Lite TTS",
     "description": "Default; suited to efficient narration production."},
    {"id": "gemini-3.8-flash-tts", "label": "Gemini 3.8 Flash TTS",
     "description": "Expressive narration and complex dialogue."},
)
GEMINI_TTS_VOICES = (
    ("Kore", "Firm"), ("Zephyr", "Bright"), ("Puck", "Upbeat"),
    ("Charon", "Informative"), ("Fenrir", "Excitable"), ("Leda", "Youthful"),
    ("Orus", "Firm"), ("Aoede", "Breezy"), ("Callirrhoe", "Easy-going"),
    ("Autonoe", "Bright"), ("Enceladus", "Breathy"), ("Iapetus", "Clear"),
    ("Umbriel", "Easy-going"), ("Algieba", "Smooth"), ("Despina", "Smooth"),
    ("Erinome", "Clear"), ("Algenib", "Gravelly"), ("Rasalgethi", "Informative"),
    ("Laomedeia", "Upbeat"), ("Achernar", "Soft"), ("Alnilam", "Firm"),
    ("Schedar", "Even"), ("Gacrux", "Mature"), ("Pulcherrima", "Forward"),
    ("Achird", "Friendly"), ("Zubenelgenubi", "Casual"), ("Vindemiatrix", "Gentle"),
    ("Sadachbia", "Lively"), ("Sadaltager", "Knowledgeable"), ("Sulafat", "Warm"),
)
DEFAULT_MODEL = "gemini-3.8-flash-lite-tts"
DEFAULT_VOICE = "Charon"
MAX_API_KEY_SLOTS = 152


class GeminiTTSConfigError(ValueError):
    pass


def _is_placeholder(value: str) -> bool:
    normalized = value.strip().lower()
    return (not normalized or normalized.startswith(("replace-with-", "paste-", "your_"))
            or normalized == "todo")


def inspect_api_keys(env: Mapping[str, str | None] | None = None):
    values = os.environ if env is None else env
    out_of_range = []
    for name in values:
        match = re.fullmatch(r"GOOGLE_API_KEY_(\d+)", name)
        if match and not 1 <= int(match.group(1)) <= MAX_API_KEY_SLOTS:
            out_of_range.append(int(match.group(1)))
    if out_of_range:
        raise GeminiTTSConfigError("GOOGLE_API_KEY slot index must be between 1 and 152")
    indexed = []
    for slot in range(1, MAX_API_KEY_SLOTS + 1):
        value = values.get(f"GOOGLE_API_KEY_{slot}")
        if value is not None and not _is_placeholder(value):
            indexed.append(ApiKeyEntry(slot, value.strip()))
    if not indexed:
        raw = values.get("GEMINI_API_KEYS_JSON")
        if not raw or raw.strip() in ("", "[]"):
            return (), ()
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise GeminiTTSConfigError("GEMINI_API_KEYS_JSON must be a valid JSON array") from exc
        if not isinstance(parsed, list) or len(parsed) > MAX_API_KEY_SLOTS:
            raise GeminiTTSConfigError("GEMINI_API_KEYS_JSON must be an array of at most 152 keys")
        for index, item in enumerate(parsed, 1):
            if not isinstance(item, str) or _is_placeholder(item):
                raise GeminiTTSConfigError("GEMINI_API_KEYS_JSON contains an empty or placeholder value")
            indexed.append(ApiKeyEntry(index, item.strip()))
    keys, duplicates, first = [], [], {}
    for entry in indexed:
        if entry.key in first:
            duplicates.append(DuplicateKeySlot(entry.slot, first[entry.key]))
        else:
            first[entry.key] = entry.slot
            keys.append(entry)
    return tuple(keys), tuple(duplicates)


def get_api_keys():
    return inspect_api_keys()[0]


def get_api_key_by_slot(slot: int, env: Mapping[str, str | None] | None = None) -> ApiKeyEntry:
    if isinstance(slot, bool) or not isinstance(slot, int) or not 1 <= slot <= MAX_API_KEY_SLOTS:
        raise GeminiTTSConfigError("Credential slot must be an integer between 1 and 152")
    keys, _duplicates = inspect_api_keys(env)
    selected = next((item for item in keys if item.slot == slot), None)
    if selected is None:
        raise GeminiTTSConfigError(f"GOOGLE_API_KEY_{slot} is not configured or is a duplicate slot")
    return selected


def is_gemini_model(value: str) -> bool:
    return any(item["id"] == value for item in GEMINI_TTS_MODELS)


def is_gemini_voice(value: str) -> bool:
    return any(item[0] == value for item in GEMINI_TTS_VOICES)


def resolve_model(value: str | None = None) -> str:
    return value if value and is_gemini_model(value) else DEFAULT_MODEL


def resolve_voice(value: str | None = None) -> str:
    return value if value and is_gemini_voice(value) else DEFAULT_VOICE


def select_random_api_key(env: Mapping[str, str | None] | None = None) -> ApiKeyEntry:
    """Select one configured, unique Gemini key uniformly for one generation job."""
    keys, _duplicates = inspect_api_keys(env)
    if not keys:
        raise GeminiTTSConfigError("No Gemini API keys are configured")
    return secrets.choice(keys)
