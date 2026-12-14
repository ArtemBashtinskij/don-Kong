"""Загрузка пользовательской музыки целиком."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pygame

SOURCE = "Michael_Jackson_Smooth_Criminal_Instrumental_Official_Audio.mp3"


def decode_music(data: bytes) -> pygame.mixer.Sound:
    track = pygame.mixer.Sound(file=BytesIO(data))
    if track.get_length() < 3:
        raise ValueError("Слишком короткая запись")
    return track


def from_recording(path: Path) -> pygame.mixer.Sound | None:
    try:
        return decode_music(path.read_bytes())
    except (OSError, pygame.error, ValueError, MemoryError):
        return None
