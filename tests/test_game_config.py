"""Tests for configurable game rules and score tables."""

import tempfile
import unittest
from pathlib import Path
from random import Random

from game_config import load_game_config


class GameConfigTests(unittest.TestCase):
    def test_default_configuration_loads_without_file(self):
        config = load_game_config(Path("file-that-does-not-exist.ini"))
        self.assertGreater(config.jump_over_hat_score, 0)
        self.assertGreater(config.under_jumping_hat_score, 0)
        self.assertTrue(config.hats)
        self.assertTrue(config.powerups)

    def test_config_has_unique_hat_ids(self):
        config = load_game_config()
        ids = [hat.key for hat in config.hats]
        self.assertEqual(len(ids), len(set(ids)))

    def test_powerup_lookup(self):
        config = load_game_config()
        for definition in config.powerups:
            self.assertEqual(config.powerup(definition.key).key, definition.key)


if __name__ == "__main__":
    unittest.main()
