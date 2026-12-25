"""Regression tests for per-generation random Gemini credential selection."""
import unittest
from unittest.mock import patch

from cinematic_studio.audio.gemini_config import (
    GeminiTTSConfigError,
    select_random_api_key,
)


class RandomGeminiCredentialSelectionTests(unittest.TestCase):
    def test_selects_only_unique_configured_slots(self):
        env = {
            "GOOGLE_API_KEY_1": "key-a",
            "GOOGLE_API_KEY_2": "key-b",
            "GOOGLE_API_KEY_3": "key-a",
            "GOOGLE_API_KEY_4": "replace-with-placeholder",
        }
        with patch("cinematic_studio.audio.gemini_config.secrets.choice", side_effect=lambda items: items[-1]) as choose:
            selected = select_random_api_key(env)
        self.assertEqual(selected.slot, 2)
        self.assertEqual(selected.key, "key-b")
        self.assertEqual([entry.slot for entry in choose.call_args.args[0]], [1, 2])

    def test_selection_is_per_call_and_uses_secure_random_choice(self):
        env = {"GOOGLE_API_KEY_1": "key-a", "GOOGLE_API_KEY_2": "key-b"}
        selected_indices = iter((0, 1))
        with patch("cinematic_studio.audio.gemini_config.secrets.choice", side_effect=lambda items: items[next(selected_indices)]) as choose:
            first = select_random_api_key(env)
            second = select_random_api_key(env)
        self.assertEqual((first.slot, second.slot), (1, 2))
        self.assertEqual(choose.call_count, 2)

    def test_empty_configuration_fails_closed(self):
        with self.assertRaises(GeminiTTSConfigError):
            select_random_api_key({})


if __name__ == "__main__":
    unittest.main()
