"""Пути к ресурсам, шрифты и небольшие вспомогательные функции."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from user_data import data_dir

import pygame

ROOT_DIR = Path(__file__).resolve().parent
SPRITES_DIR = ROOT_DIR / "sprites"

_FONT_CACHE: dict[tuple[int, bool], pygame.font.Font] = {}


@lru_cache(maxsize=32)
def arcade(size: int) -> pygame.font.Font:
    """Press Start 2P, кириллица и латиница. Размер в пикселях."""
    try:
        return pygame.font.Font(str(ROOT_DIR / "fonts" / "PressStart2P-Regular.ttf"), size)
    except (OSError, pygame.error):
        return font(size, True)


def font(size: int, bold: bool = False) -> pygame.font.Font:
    """Кэшированный шрифт с поддержкой кириллицы.

    DejaVu Sans есть почти во всех Linux-сборках, а запасные варианты
    помогают на Windows/macOS.
    """
    key = (size, bold)
    cached = _FONT_CACHE.get(key)
    if cached is None:
        cached = pygame.font.SysFont(
            "dejavusans,verdana,arial,freesans,sans", size, bold=bold
        )
        _FONT_CACHE[key] = cached
    return cached


CUSTOM = data_dir(__file__) / "custom"


@lru_cache(maxsize=96)
def pixel_sprite(name: str, size: int, mirror: bool = False) -> pygame.Surface:
    """Масштабирует пиксельные кадры без сглаживания и убирает фон палитры."""
    if mirror:
        # Отражаем готовый кадр, чтобы округление масштаба не смещало пиксели.
        return pygame.transform.flip(pixel_sprite(name, size), True, False)
    image = pygame.image.load(str(SPRITES_DIR / name)).convert()
    image.set_colorkey((0, 45, 63))
    return pygame.transform.scale(image, (size, size))


@lru_cache(maxsize=128)
def custom_sprite(name: str, size: tuple[int, int]) -> pygame.Surface | None:
    """PNG до 2048×2048. Размер и положение хитбокса остаются прежними."""
    path = CUSTOM / name
    try:
        with path.open("rb") as file:
            header = file.read(24)
            if (header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR"
                    or not all(0 < int.from_bytes(header[i:i+4], "big") <= 2048
                               for i in (16, 20))):
                return None
            file.seek(0)
            image = pygame.image.load(file, "sprite.png").convert_alpha()
        if not image.get_bounding_rect():
            return None
        result = pygame.Surface(size, pygame.SRCALPHA)
        target = image.get_rect().fit(result.get_rect())
        target.midbottom = result.get_rect().midbottom
        if not target.width or not target.height:
            return None
        result.blit(pygame.transform.smoothscale(image, target.size), target)
        return result if result.get_bounding_rect() else None
    except (OSError, pygame.error, ValueError):
        return None


def load_kong_sprite(filename: str, scale: int = 3) -> pygame.Surface:
    size = 48 * scale, 36 * scale
    replacement = custom_sprite(f"Kong/{filename}", size) or custom_sprite("kong.png", size)
    if replacement is not None:
        return replacement
    for frame in (filename, "idle.png"):
        try:
            image = pygame.image.load(str(SPRITES_DIR / "Kong" / frame)).convert_alpha()
            image.set_colorkey((0, 45, 63))
            return pygame.transform.scale(image, size)
        except (OSError, pygame.error, ValueError):
            continue
    fallback = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.ellipse(fallback, (126, 78, 64), fallback.get_rect())
    return fallback


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))
