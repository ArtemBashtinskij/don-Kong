"""Небольшой синтезатор звуков и фоновой музыки.

Внешних аудиофайлов нет: все эффекты генерируются при запуске. Это
избавляет от лишних ресурсов и позволяет игре работать на любой машине.
Если аудиоустройство недоступно, игра просто продолжает работать без звука.
"""

from __future__ import annotations

import math
import random
from array import array

import pygame

from settings import Settings


class Audio:
    SAMPLE_RATE = 44100

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.available = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.music: pygame.mixer.Sound | None = None
        self._music_playing = False

        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(self.SAMPLE_RATE, -16, 2, 512)
            self.channels = pygame.mixer.get_init()[2]
            self.available = True
        except pygame.error:
            self.channels = 2
            return

        self.sounds = self._build_sounds()
        self.music = self._build_music()
        self.apply_settings()

    # ------------------------------------------------------------------ synth
    def _frames(self, samples: list[float]) -> pygame.mixer.Sound:
        """Преобразует моно-сэмплы в буфер Pygame нужной канальности."""
        peak = max(1.0, max((abs(value) for value in samples), default=1.0))
        if peak > 1.0:
            samples = [value / peak for value in samples]
        data = array("h")
        for value in samples:
            pcm = int(max(-1.0, min(1.0, value)) * 32767)
            for _ in range(self.channels):
                data.append(pcm)
        return pygame.mixer.Sound(buffer=data.tobytes())

    def _tone(
        self,
        frequency: float,
        duration: float,
        volume: float = 0.3,
        wave: str = "square",
        start_phase: float = 0.0,
    ) -> list[float]:
        count = max(1, int(self.SAMPLE_RATE * duration))
        result: list[float] = []
        attack = max(1, int(count * 0.08))
        release = max(1, int(count * 0.28))
        for index in range(count):
            phase = start_phase + 2.0 * math.pi * frequency * index / self.SAMPLE_RATE
            if wave == "sine":
                sample = math.sin(phase)
            elif wave == "triangle":
                sample = 2.0 / math.pi * math.asin(math.sin(phase))
            else:
                sample = 1.0 if math.sin(phase) >= 0 else -1.0
            envelope = 1.0
            if index < attack:
                envelope = index / attack
            elif index > count - release:
                envelope = max(0.0, (count - index) / release)
            result.append(sample * envelope * volume)
        return result

    def _sequence(self, notes: list[tuple[float, float, str]], volume: float = 0.35) -> list[float]:
        result: list[float] = []
        for frequency, duration, wave in notes:
            if frequency <= 0:
                result.extend([0.0] * int(self.SAMPLE_RATE * duration))
            else:
                result.extend(self._tone(frequency, duration, volume, wave))
        return result

    def _whoosh(self, duration: float = 0.18, volume: float = 0.24) -> list[float]:
        count = int(self.SAMPLE_RATE * duration)
        rng = random.Random(7)
        result = []
        for index in range(count):
            progress = index / max(1, count - 1)
            envelope = math.sin(progress * math.pi) * (0.4 + progress * 0.6)
            noise = rng.uniform(-1.0, 1.0)
            sweep = math.sin(2 * math.pi * (180 + 700 * progress) * index / self.SAMPLE_RATE)
            result.append((noise * 0.55 + sweep * 0.45) * envelope * volume)
        return result

    def _glide(self, start: float, end: float, duration: float) -> list[float]:
        """Плавное изменение высоты с мягкой атакой и затуханием."""
        count = max(2, round(self.SAMPLE_RATE * duration))
        phase = 0.0
        samples = []
        for i in range(count):
            t = i / (count - 1)
            phase += math.tau * (start + (end - start) * t) / self.SAMPLE_RATE
            envelope = min(1.0, t * 14, (1 - t) * 4)
            voice = math.sin(phase) + 0.35 * math.sin(phase * 2)
            samples.append(0.24 * envelope * voice)
        return samples

    def _laugh(self) -> list[float]:
        """Три нисходящих слога с короткими паузами."""
        samples = []
        for pitch, duration in ((185, 0.14), (165, 0.15), (140, 0.21)):
            samples.extend(self._glide(pitch, pitch * 0.55, duration))
            samples.extend([0.0] * round(0.045 * self.SAMPLE_RATE))
        return samples

    def _build_sounds(self) -> dict[str, pygame.mixer.Sound]:
        bank: dict[str, pygame.mixer.Sound] = {}
        bank["select"] = self._frames(
            self._sequence([(660, 0.045, "square"), (990, 0.075, "square")], 0.25)
        )
        bank["move"] = self._frames(self._sequence([(360, 0.045, "square")], 0.16))
        bank["jump"] = self._frames(self._glide(255, 670, 0.14))
        bank["land"] = self._frames(self._sequence([(120, 0.06, "triangle")], 0.2))
        bank["climb"] = self._frames(
            self._sequence([(240, 0.035, "triangle"), (200, 0.035, "triangle")], 0.13)
        )
        bank["throw"] = self._frames(self._whoosh())
        bank["hat_land"] = self._frames(
            self._sequence([(170, 0.04, "triangle"), (120, 0.05, "triangle")], 0.15)
        )
        bank["hit"] = self._frames(
            self._sequence(
                [(320, 0.07, "square"), (240, 0.07, "square"), (150, 0.12, "square"), (80, 0.2, "triangle")],
                0.3,
            )
        )
        bank["game_over"] = self._frames(
            self._sequence(
                [(392, 0.16, "triangle"), (330, 0.16, "triangle"), (262, 0.2, "triangle"), (175, 0.4, "sine")],
                0.3,
            )
        )
        bank["win"] = self._frames(
            self._sequence(
                [
                    (523, 0.12, "square"),
                    (659, 0.12, "square"),
                    (784, 0.12, "square"),
                    (1046, 0.3, "triangle"),
                ],
                0.3,
            )
        )
        bank["pause"] = self._frames(
            self._sequence([(440, 0.05, "triangle"), (330, 0.08, "triangle")], 0.18)
        )
        bank["powerup"] = self._frames(
            self._sequence(
                [(523, 0.06, "triangle"), (659, 0.06, "triangle"), (880, 0.11, "triangle")],
                0.24,
            )
        )
        bank["checkpoint"] = self._frames(
            self._sequence(
                [(659, 0.09, "triangle"), (0, 0.03, "sine"), (880, 0.18, "triangle")],
                0.23,
            )
        )
        bank["hammer"] = self._frames(
            self._sequence([(1200, 0.025, "square"), (780, 0.045, "triangle")], 0.16)
        )
        bank["stomp"] = self._frames(
            self._sequence(
                [(150, 0.045, "square"), (280, 0.04, "triangle"), (620, 0.06, "triangle")],
                0.22,
            )
        )
        bank["armor_break"] = self._frames(
            self._sequence(
                [(980, 0.04, "square"), (740, 0.05, "square"), (420, 0.08, "triangle")],
                0.25,
            )
        )
        bank["zap"] = self._frames(
            self._sequence(
                [
                    (1560, 0.03, "square"),
                    (0, 0.02, "sine"),
                    (1180, 0.04, "square"),
                    (0, 0.025, "sine"),
                    (760, 0.07, "square"),
                ],
                0.22,
            )
        )
        bank["laugh"] = self._frames(self._laugh())
        return bank

    def _build_music(self) -> pygame.mixer.Sound | None:
        """Мрачная чиптюн-тема в духе нуарного аркадного автомата."""
        beat = 0.58
        beats = 16
        count = int(self.SAMPLE_RATE * beat * beats)
        samples = [0.0] * count
        rng = random.Random(11)

        bass_notes = [73.42, 73.42, 87.31, 82.41, 65.41, 73.42, 98.0, 82.41]
        melody = [293.66, 349.23, 392.0, 349.23, 293.66, 261.63, 293.66, 392.0,
                  349.23, 293.66, 261.63, 233.08, 261.63, 293.66, 349.23, 392.0]

        for index in range(count):
            time = index / self.SAMPLE_RATE
            beat_index = int(time / beat) % beats
            into_beat = (time % beat) / beat
            value = 0.0

            # Мягкая басовая линия.
            bass_frequency = bass_notes[beat_index // 2]
            bass_phase = 2 * math.pi * bass_frequency * time
            bass_env = max(0.0, 1.0 - into_beat * 0.9)
            value += math.sin(bass_phase) * 0.18 * bass_env

            # Редкая мелодия с «джазовой» задержкой на второй половине такта.
            melody_frequency = melody[beat_index]
            melody_phase = 2 * math.pi * melody_frequency * time
            melody_env = max(0.0, math.sin(math.pi * min(1.0, into_beat * 1.4)))
            value += math.sin(melody_phase) * 0.075 * melody_env
            value += math.sin(melody_phase * 2) * 0.02 * melody_env

            # Тихий щелчок метронома.
            click_env = max(0.0, 1.0 - into_beat * 22.0)
            if click_env > 0:
                value += rng.uniform(-0.08, 0.08) * click_env

            samples[index] = value
        return self._frames(samples)

    # ----------------------------------------------------------------- public
    def play(self, name: str) -> None:
        if not self.available or not self.settings.sound_enabled:
            return
        sound = self.sounds.get(name)
        if sound is None:
            return
        sound.set_volume(self.settings.volume)
        sound.play()

    def start_music(self) -> None:
        if not self.available or self.music is None:
            return
        if not self.settings.music_enabled:
            return
        if not self._music_playing:
            self.music.set_volume(self.settings.music_volume)
            self.music.play(loops=-1, fade_ms=600)
            self._music_playing = True

    def stop_music(self) -> None:
        if self.available and self._music_playing:
            if self.music is not None:
                self.music.stop()
            self._music_playing = False

    def apply_settings(self) -> None:
        if not self.available:
            return
        if self.music is not None:
            self.music.set_volume(self.settings.music_volume)
        if self.settings.music_enabled:
            self.start_music()
        elif self._music_playing:
            if self.music is not None:
                self.music.stop()
            self._music_playing = False

    def close(self) -> None:
        if self.available:
            pygame.mixer.stop()
