"""Пути к ресурсам, шрифты и небольшие вспомогательные функции."""

from __future__ import annotations

from pathlib import Path

import pygame

ROOT_DIR = Path(__file__).resolve().parent
SPRITES_DIR = ROOT_DIR / "sprites"

_FONT_CACHE: dict[tuple[int, bool], pygame.font.Font] = {}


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


def load_kong_sprite(filename: str, scale: int = 3) -> pygame.Surface:
    """Загружает спрайт Kong и убирает темно-бирюзовый фон.

    Спрайты нарисованы без альфа-канала, но с одинаковым цветом фона
    (0, 45, 63). Он становится прозрачным, поэтому Kong нормально
    смотрится на любом фоне.
    """
    path = SPRITES_DIR / "Kong" / filename
    image = pygame.image.load(str(path)).convert()
    background = (0, 45, 63)
    image.set_colorkey(background)
    if scale != 1:
        image = pygame.transform.scale(
            image, (image.get_width() * scale, image.get_height() * scale)
        )
        image.set_colorkey(background)
    return image


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))
