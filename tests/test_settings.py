"""Regression tests for settings and difficulty."""

import json
import tempfile
import unittest
from pathlib import Path

from settings import DIFFICULTIES, Settings, resolution_from_name


class SettingsTests(unittest.TestCase):
    def test_invalid_resolution_uses_default(self):
        self.assertEqual(resolution_from_name("broken"), (1024, 768))
        self.assertEqual(resolution_from_name("999x999"), (1024, 768))

    def test_difficulty_cycle_wraps(self):
        settings = Settings(difficulty="hard")
        settings.cycle_difficulty(1)
        self.assertEqual(settings.difficulty, "easy")

    def test_difficulty_configuration(self):
        self.assertGreater(DIFFICULTIES["easy"]["lives"], DIFFICULTIES["hard"]["lives"])
        self.assertLess(DIFFICULTIES["hard"]["spawn_interval"],
                        DIFFICULTIES["easy"]["spawn_interval"])

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            original = Settings(difficulty="hard", volume=0.4)
            original.save(path)
            restored = Settings.load(path)
            self.assertEqual(restored.difficulty, "hard")
            self.assertEqual(restored.volume, 0.4)

    def test_invalid_json_recovers(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            path.write_text("{", encoding="utf-8")
            self.assertEqual(Settings.load(path).difficulty, "normal")


if __name__ == "__main__":
    unittest.main()
