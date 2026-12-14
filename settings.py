"""Настройки игры и общие константы.

Все настройки хранятся в settings.json рядом с игрой. Файл создается
автоматически при первом изменении.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

# Виртуальное разрешение. Вся игра рисуется в этом размере,
# а окно масштабирует картинку с сохранением пропорций.
WIDTH, HEIGHT = 800, 600
FPS = 60
TITLE = "DON KONG: Шляпная лихорадка"

ROOT_DIR = Path(__file__).resolve().parent
SETTINGS_FILE = ROOT_DIR / "settings.json"

RESOLUTIONS: tuple[tuple[int, int], ...] = (
    (800, 600),
    (960, 720),
    (1024, 768),
    (1280, 720),
    (1280, 800),
    (1440, 900),
    (1600, 900),
    (1920, 1080),
)

DEFAULT_RESOLUTION = (1024, 768)
DEFAULT_RESOLUTION_NAME = "1024x768"

DIFFICULTIES: dict[str, dict[str, float | int | str]] = {
    "easy": {
        "label": "Лёгкая",
        "spawn_interval": 3.3,
        "hat_speed": 78.0,
        "lives": 5,
    },
    "normal": {
        "label": "Обычная",
        "spawn_interval": 2.35,
        "hat_speed": 100.0,
        "lives": 3,
    },
    "hard": {
        "label": "Сложная",
        "spawn_interval": 1.65,
        "hat_speed": 124.0,
        "lives": 3,
    },
}
DIFFICULTY_ORDER = ("easy", "normal", "hard")


def resolution_name(resolution: tuple[int, int]) -> str:
    return f"{resolution[0]}x{resolution[1]}"


def resolution_from_name(name: str) -> tuple[int, int]:
    """Превращает строку вида 1280x720 в пару чисел."""
    try:
        width, height = (int(part) for part in name.lower().split("x", 1))
    except (TypeError, ValueError):
        return DEFAULT_RESOLUTION
    if (width, height) not in RESOLUTIONS:
        return DEFAULT_RESOLUTION
    return width, height


@dataclass
class Settings:
    resolution: str = DEFAULT_RESOLUTION_NAME
    fullscreen: bool = False
    sound_enabled: bool = True
    music_enabled: bool = True
    volume: float = 0.65
    music_volume: float = 0.35
    show_fps: bool = False
    difficulty: str = "normal"

    # ------------------------------------------------------------------ utils
    @property
    def resolution_tuple(self) -> tuple[int, int]:
        return resolution_from_name(self.resolution)

    @property
    def difficulty_data(self) -> dict[str, float | int | str]:
        return DIFFICULTIES.get(self.difficulty, DIFFICULTIES["normal"])

    def cycle_resolution(self, step: int) -> None:
        names = [resolution_name(item) for item in RESOLUTIONS]
        index = names.index(self.resolution) if self.resolution in names else names.index(
            DEFAULT_RESOLUTION_NAME
        )
        self.resolution = names[(index + step) % len(names)]

    def cycle_difficulty(self, step: int) -> None:
        index = DIFFICULTY_ORDER.index(self.difficulty) if self.difficulty in DIFFICULTY_ORDER else 1
        self.difficulty = DIFFICULTY_ORDER[(index + step) % len(DIFFICULTY_ORDER)]

    def adjust_volume(self, step: int) -> None:
        self.volume = round(min(1.0, max(0.0, self.volume + step * 0.05)), 2)

    def adjust_music_volume(self, step: int) -> None:
        self.music_volume = round(min(1.0, max(0.0, self.music_volume + step * 0.05)), 2)

    # --------------------------------------------------------------- storage
    @classmethod
    def load(cls, path: Path = SETTINGS_FILE) -> "Settings":
        settings = cls()
        if not path.exists():
            return settings
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return settings
        if not isinstance(raw, dict):
            return settings

        if isinstance(raw.get("resolution"), str) and raw["resolution"] in {
            resolution_name(item) for item in RESOLUTIONS
        }:
            settings.resolution = raw["resolution"]
        settings.fullscreen = bool(raw.get("fullscreen", settings.fullscreen))
        settings.sound_enabled = bool(raw.get("sound_enabled", settings.sound_enabled))
        settings.music_enabled = bool(raw.get("music_enabled", settings.music_enabled))
        settings.show_fps = bool(raw.get("show_fps", settings.show_fps))
        if raw.get("difficulty") in DIFFICULTIES:
            settings.difficulty = str(raw["difficulty"])

        for field in ("volume", "music_volume"):
            try:
                value = float(raw.get(field, getattr(settings, field)))
            except (TypeError, ValueError):
                continue
            setattr(settings, field, round(min(1.0, max(0.0, value)), 2))
        return settings

    def save(self, path: Path = SETTINGS_FILE) -> None:
        try:
            path.write_text(
                json.dumps(asdict(self), ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        except OSError:
            # Игра не должна падать, если настройки не удалось записать.
            pass
