"""Regression tests for settings."""

import json
import tempfile
import unittest
from pathlib import Path

from settings import Settings, resolution_from_name


class SettingsTests(unittest.TestCase):
    def test_invalid_resolution_uses_default(self):
        self.assertEqual(resolution_from_name("broken"), (1024, 768))
        self.assertEqual(resolution_from_name("999x999"), (1024, 768))

    def test_old_difficulty_is_ignored(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            path.write_text('{"difficulty":"hard","volume":0.5}', encoding="utf-8")
            settings = Settings.load(path)
            settings.save(path)
            self.assertNotIn("difficulty", json.loads(path.read_text(encoding="utf-8")))
            self.assertEqual(settings.volume, 0.5)

    def test_resolution_wraps(self):
        settings = Settings(resolution="800x600")
        settings.cycle_resolution(-1)
        self.assertEqual(settings.resolution_tuple, (1920, 1080))

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            original = Settings(fullscreen=True, volume=0.4)
            original.save(path)
            restored = Settings.load(path)
            self.assertTrue(restored.fullscreen)
            self.assertEqual(restored.volume, 0.4)

    def test_invalid_json_recovers(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            path.write_text("{", encoding="utf-8")
            self.assertEqual(Settings.load(path), Settings())


if __name__ == "__main__":
    unittest.main()
