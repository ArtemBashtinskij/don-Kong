"""Нарезка пользовательской музыки на три петли для сцен игры."""
from array import array
import hashlib
from io import BytesIO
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


def _automatic_cues(raw, rate, channels):
    """Отсеять тихие края и разделить запись на вступление, игру и финал."""
    frames = len(raw) // channels
    # Проверяем оба канала примерно тысячу раз в секунду.
    def audible(i):
        return any(abs(raw[i*channels+c]) > 120 for c in range(channels))

    step = max(1, rate // 1000)
    first = next((i for i in range(0, frames, step) if audible(i)), frames)
    last = next((i for i in range(frames-1, first, -step) if audible(i)), first)
    duration = (last - first) / rate
    if duration < 3:
        raise ValueError("Недостаточно звучащего материала")
    start = first / rate
    intro = min(18, duration * 0.2)
    ending = min(16, duration * 0.2)
    play = min(90, duration - intro - ending)
    return {
        "menu": (start, intro - 0.12),
        "game": (start + intro, play - 0.12),
        "result": (start + duration - ending, ending - 0.12),
    }


def split_music(data: bytes) -> dict[str, pygame.mixer.Sound]:
    rate, fmt, channels = pygame.mixer.get_init()
    if fmt != -16:
        raise ValueError("Нужен 16-битный микшер")
    source = pygame.mixer.Sound(file=BytesIO(data))
    raw = memoryview(source).cast("B").cast("h")
    original = hashlib.sha256(data).hexdigest() == DIGEST
    cues = CUES if original else _automatic_cues(raw, rate, channels)
    return {
        name: pygame.mixer.Sound(buffer=loop_pcm(
            raw, rate, channels, start, period, 0.045 if original else 0.115))
        for name, (start, period) in cues.items()
    }


def from_recording(path: Path) -> dict[str, pygame.mixer.Sound]:
    try:
        if path.is_file():
            return split_music(path.read_bytes())
    except (OSError, pygame.error, ValueError, MemoryError):
        pass
    return {}
