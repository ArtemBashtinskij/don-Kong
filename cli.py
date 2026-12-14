"""Command-line options for launching Don Kong."""

from __future__ import annotations

import argparse

from settings import DIFFICULTIES, Settings


def nonempty_name(raw: str) -> str:
    """Validate a player name and normalize surrounding whitespace."""
    value = raw.strip()
    if not value:
        raise argparse.ArgumentTypeError("Player name must not be empty")
    return value


def build_parser() -> argparse.ArgumentParser:
    """Create the public command-line interface."""
    parser = argparse.ArgumentParser(description="Don Kong: Шляпная лихорадка")
    parser.add_argument("--player", type=nonempty_name, default="Player",
                        help="Имя игрока для сохранения результатов")
    parser.add_argument("--difficulty", choices=tuple(DIFFICULTIES), default=None,
                        help="Сложность: easy, normal или hard")
    parser.add_argument("--no-sound", action="store_true",
                        help="Выключить звуковые эффекты и музыку")
    parser.add_argument("--simulate", action="store_true", help="Проверить игровую логику без окна")
    return parser


def apply_arguments(args: argparse.Namespace, settings: Settings) -> None:
    """Apply temporary launch overrides without modifying settings.json."""
    if args.difficulty is not None:
        settings.difficulty = args.difficulty
    if args.no_sound:
        settings.sound_enabled = False
        settings.music_enabled = False
