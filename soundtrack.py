"""Музыкальные петли для конкретного инструментального микса, без внешнего кодека."""
from array import array
import hashlib
from pathlib import Path

import pygame

SOURCE = "Michael_Jackson_Smooth_Criminal_Instrumental_Official_Audio.mp3"
DIGEST = "3ac96d235abda30674bb5df07958de8c93e6f470e038501c1256b76e792b447e"

# Начало и период в секундах. Сетка записи немного медленнее 120 BPM.
CUES = {
    "menu": (16.930, 12.011),
    "game": (30.945, 64.057778),
    "result": (95.002, 16.014875),
}


def loop_pcm(raw: memoryview, rate: int, channels: int, start: float,
             period: float, blend: float = 0.045) -> bytes:
    """Смешать продолжение после границы с началом, сохранив период петли."""
    offset = round(start * rate) * channels
    length = round(period * rate) * channels
    fade = round(blend * rate)
    end = offset + length
    if offset < 0 or fade < 2 or length < fade*channels or end + fade*channels > len(raw):
        raise ValueError("Недостаточно данных для музыкальной петли")
    clip = array("h", raw[offset:end].tobytes())
    for i in range(fade):
        t = i / (fade - 1)
        weight = t * t * (3 - 2*t)
        for channel in range(channels):
            j = i * channels + channel
            clip[j] = round(raw[end+j] * (1-weight) + clip[j] * weight)
    return clip.tobytes()


def from_recording(path: Path) -> dict[str, pygame.mixer.Sound]:
    """Не применять таймкоды этой записи к другим версиям песни."""
    try:
        if not path.is_file() or path.stat().st_size != 4066878:
            return {}
        if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
            return {}
        rate, fmt, channels = pygame.mixer.get_init()
        if fmt != -16:
            return {}
        source = pygame.mixer.Sound(str(path))
        raw = memoryview(source.get_raw()).cast("h")
        return {
            name: pygame.mixer.Sound(buffer=loop_pcm(raw, rate, channels, start, period))
            for name, (start, period) in CUES.items()
        }
    except (OSError, pygame.error, ValueError):
        return {}
