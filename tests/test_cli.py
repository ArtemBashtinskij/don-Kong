"""Command-line argument validation tests."""

import unittest
from cli import build_parser, apply_arguments
from settings import Settings


class CommandLineTests(unittest.TestCase):
    def test_default_arguments(self):
        args = build_parser().parse_args([])
        self.assertEqual(args.player, "Player")
        self.assertIsNone(args.difficulty)

    def test_difficulty_override(self):
        args = build_parser().parse_args(["--player", "Alex", "--difficulty", "hard",
                                          "--no-sound"])
        settings = Settings()
        apply_arguments(args, settings)
        self.assertEqual(settings.difficulty, "hard")
        self.assertFalse(settings.sound_enabled)

    def test_invalid_difficulty(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["--difficulty", "impossible"])

    def test_empty_player_name(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["--player", "  "])


if __name__ == "__main__":
    unittest.main()
