"""Gemini TTS tests using synthetic keys and mocked HTTP responses only."""
from __future__ import annotations

import base64
import io
import json
import unittest
import urllib.error
from unittest.mock import patch

from cinematic_studio.audio.gemini_config import (
    DEFAULT_MODEL, DEFAULT_VOICE, GEMINI_TTS_VOICES, inspect_api_keys,
    resolve_model, resolve_voice,
)
from cinematic_studio.audio.gemini_tts import GeminiTTSClient, GeminiTTSError, _pcm_to_wav


class GeminiConfigTests(unittest.TestCase):
    def test_reads_152_slots_preserving_slot_ids_without_echoing_secrets(self):
        env = {f"GOOGLE_API_KEY_{i}": f"synthetic-secret-{i}" for i in range(1, 153)}
        keys, duplicates = inspect_api_keys(env)
        self.assertEqual(152, len(keys))
        self.assertEqual(152, keys[-1].slot)
        self.assertEqual((), duplicates)

    def test_deduplicates_credentials_and_reports_slot_mapping(self):
        keys, duplicates = inspect_api_keys({
            "GOOGLE_API_KEY_2": "synthetic-a", "GOOGLE_API_KEY_9": "synthetic-a",
            "GOOGLE_API_KEY_10": "synthetic-b",
        })
        self.assertEqual([2, 10], [key.slot for key in keys])
        self.assertEqual((9, 2), (duplicates[0].slot, duplicates[0].duplicate_of))

    def test_reads_json_fallback_and_fails_closed_for_bad_range(self):
        keys, _ = inspect_api_keys({"GEMINI_API_KEYS_JSON": '["synthetic-a","synthetic-b"]'})
        self.assertEqual([1, 2], [key.slot for key in keys])
        with self.assertRaises(ValueError):
            inspect_api_keys({"GOOGLE_API_KEY_153": "synthetic"})

    def test_model_and_voice_catalogs_are_exact_and_validated(self):
        self.assertEqual("gemini-3.8-flash-lite-tts", DEFAULT_MODEL)
        self.assertEqual("Charon", DEFAULT_VOICE)
        self.assertEqual(30, len(GEMINI_TTS_VOICES))
        self.assertEqual(DEFAULT_MODEL, resolve_model("unknown"))
        self.assertEqual(DEFAULT_VOICE, resolve_voice("unknown"))
        self.assertEqual("Puck", resolve_voice("Puck"))


class GeminiTTSClientTests(unittest.TestCase):
    def test_sends_documented_generate_content_schema_and_exact_text(self):
        wav = _pcm_to_wav(b"\\x00\\x00" * 2400)
        payload_response = {"candidates": [{"content": {"parts": [{
            "inlineData": {"data": base64.b64encode(wav).decode(), "mimeType": "audio/wav"}
        }]}}]}
        class Response:
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def read(self): return json.dumps(payload_response).encode()
        def fake_urlopen(request, timeout):
            request_data = json.loads(request.data)
            self.assertIn("models/gemini-3.8-flash-tts:generateContent", request.full_url)
            self.assertEqual("sample text", request_data["contents"][0]["parts"][0]["text"])
            self.assertEqual({"style": "warm and clear"}, request_data["contents"][0]["parts"][0]["speechMetadata"])
            self.assertEqual(["AUDIO"], request_data["generationConfig"]["responseModalities"])
            self.assertEqual("Puck", request_data["generationConfig"]["speechConfig"]["voiceConfig"]["voice"])
            self.assertEqual("synthetic-secret", request.get_header("X-goog-api-key"))
            self.assertEqual(120, timeout)
            return Response()
        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = GeminiTTSClient().synthesize(
                "sample text", "synthetic-secret", model="gemini-3.8-flash-tts",
                voice="Puck", style="warm and clear",
            )
        self.assertTrue(result.wav_bytes.startswith(b"RIFF"))
        self.assertEqual("Puck", result.voice)
    def test_extracts_pcm_audio_from_generate_content_parts(self):
        pcm = b"\\x00\\x00" * 2400
        response_data = {"candidates": [{"content": {"parts": [{
            "inlineData": {"data": base64.b64encode(pcm).decode(), "mimeType": "audio/pcm;rate=24000"}
        }]}}]}
        class Response:
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def read(self): return json.dumps(response_data).encode()
        with patch("urllib.request.urlopen", return_value=Response()):
            result = GeminiTTSClient().synthesize("text", "synthetic-secret")
        self.assertTrue(result.wav_bytes.startswith(b"RIFF"))
        self.assertEqual(19244, len(result.wav_bytes))
    def test_quota_failure_does_not_fallback_to_another_key(self):
        error = urllib.error.HTTPError(
            "https://example.test", 429, "quota", {}, io.BytesIO(b"RESOURCE_EXHAUSTED")
        )
        client = GeminiTTSClient(opener=lambda *args, **kwargs: None)
        def fail_request(*args, **kwargs):
            raise error
        client.opener = fail_request
        with self.assertRaises(GeminiTTSError) as raised:
            client.synthesize("text", "selected-key")
        self.assertEqual(429, raised.exception.status_code)
        self.assertIn("no credential fallback", str(raised.exception).lower())

    def test_rejects_invalid_payload_without_fabricating_mock_audio(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def read(self): return b'{"candidates":[]}'
        with patch("urllib.request.urlopen", return_value=Response()):
            with self.assertRaises(GeminiTTSError):
                GeminiTTSClient().synthesize("text", "synthetic-key")


if __name__ == "__main__":
    unittest.main()
