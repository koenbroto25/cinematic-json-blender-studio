from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from cinematic_studio.audio.environment import EnvironmentLoadError, load_local_environment
from cinematic_studio.audio.gemini_config import get_api_key_by_slot


class LocalEnvironmentTests(unittest.TestCase):
    def test_loads_local_env_without_echoing_values(self):
        old = os.environ.pop("GOOGLE_API_KEY_152", None)
        try:
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / ".env"
                path.write_text("# sample\nGOOGLE_API_KEY_152=synthetic-secret-value\nTTS_PROVIDER=gemini\n", encoding="utf-8")
                report = load_local_environment(path)
            self.assertEqual(2, report["variable_count"])
            self.assertFalse(report["secret_values_exposed"])
            key = get_api_key_by_slot(152)
            self.assertEqual(152, key.slot)
            self.assertEqual("synthetic-secret-value", key.key)
        finally:
            if old is None:
                os.environ.pop("GOOGLE_API_KEY_152", None)
            else:
                os.environ["GOOGLE_API_KEY_152"] = old

    def test_missing_env_is_explicit_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(EnvironmentLoadError):
                load_local_environment(Path(directory) / "missing.env")

    def test_existing_environment_is_not_overwritten_unless_requested(self):
        previous = os.environ.get("TTS_TEST_SETTING")
        os.environ["TTS_TEST_SETTING"] = "existing"
        try:
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / ".env"
                path.write_text("TTS_TEST_SETTING=file-value\n", encoding="utf-8")
                load_local_environment(path)
                self.assertEqual("existing", os.environ["TTS_TEST_SETTING"])
                load_local_environment(path, override=True)
                self.assertEqual("file-value", os.environ["TTS_TEST_SETTING"])
        finally:
            if previous is None:
                os.environ.pop("TTS_TEST_SETTING", None)
            else:
                os.environ["TTS_TEST_SETTING"] = previous


if __name__ == "__main__":
    unittest.main()
