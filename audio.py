"""Небольшой синтезатор звуков и фоновой музыки.

При недоступности MP3 поражения используется синтезированный сигнал.
Если аудиоустройство недоступно, игра просто продолжает работать без звука.
"""

from __future__ import annotations

from pathlib import Path
import math
import random
from array import array

import pygame

from settings import Settings
from soundtrack import SOURCE, from_recording, split_music


class Audio:
    SAMPLE_RATE = 44100

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.available = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.music: pygame.mixer.Sound | None = None
        self._music_playing = False
        self.loops = {}

        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(self.SAMPLE_RATE, -16, 2, 512)
            self.channels = pygame.mixer.get_init()[2]
            self.available = True
        except pygame.error:
            self.channels = 2
            return

        self.sounds = self._build_sounds()
        folder = Path(__file__).resolve().parent / "custom" / "music"
        for name in ("selected.audio", SOURCE, "Smooth Criminal.mp3", "smooth_criminal.mp3"):
            self.loops = from_recording(folder / name)
            if self.loops:
                break
        self.music = self.loops.get("menu") or self._local_track() or self._build_music()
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
        try:
            path = Path(__file__).resolve().parent / "sounds" / "game_over.mp3"
            bank["game_over"] = pygame.mixer.Sound(file=str(path))
        except (OSError, pygame.error):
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

    @staticmethod
    def _local_track():
        folder = Path(__file__).resolve().parent / "custom" / "music"
        for stem in ("Smooth Criminal", "smooth_criminal"):
            for ext in ("mp3", "ogg", "wav"):
                path = folder / f"{stem}.{ext}"
                try:
                    if path.is_file():
                        track = pygame.mixer.Sound(str(path))
                        if track.get_length() > 0:
                            return track
                except (pygame.error, OSError, ValueError):
                    continue
        return None

    def _build_music(self) -> pygame.mixer.Sound | None:
        """Ночная смена — четыре такта синкопированного баса и клавишных."""
        step = round(self.SAMPLE_RATE * 60 / 116 / 4)
        samples = [0.0] * (64 * step)
        rng = random.Random(11)

        def mix(position, sound):
            offset = position * step
            for index, value in enumerate(sound):
                samples[(offset + index) % len(samples)] += value

        kick = self._glide(109, 38, 0.13)
        snare = self._tone(189, 0.115, 0.08, "sine")
        for i in range(len(snare)):
            snare[i] += rng.uniform(-0.2, 0.2) * (1-i/len(snare))**3
        tick = [rng.uniform(-0.065, 0.065) * (1-i/1400)**3 for i in range(1400)]
        for bar, root in enumerate((55.0, 65.41, 49.0, 73.42)):
            start = bar * 16
            for beat in (0, 6, 8, 11):
                mix(start + beat, kick)
            for beat in (4, 12):
                mix(start + beat, snare)
            for beat in range(2, 16, 4):
                mix(start + beat, tick)
            for beat, interval in ((0, 0), (3, 12), (6, 7), (9, 0), (11, 12), (14, 7)):
                freq = root * 2 ** (interval / 12)
                mix(start + beat, self._tone(freq, 0.19, 0.19, "triangle"))
            third = 3 if bar in (0, 3) else 4
            for beat in (2, 10, 15):
                for interval in (third, 7, 10 if bar == 3 else 12):
                    freq = root * 4 * 2 ** (interval / 12)
                    mix(start + beat, self._tone(freq, 0.105, 0.048, "sine"))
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

    def import_recording(self, filename: str, scene: str) -> str:
        """Сначала проверить запись, затем атомарно заменить локальную копию."""
        if not self.available:
            return "Аудиоустройство недоступно"
        source = Path(filename)
        if source.suffix.lower() not in {".mp3", ".ogg", ".wav"}:
            return "Выберите MP3, OGG или WAV"
        try:
            data = source.read_bytes()
            loops = split_music(data)
        except (OSError, pygame.error, ValueError, MemoryError):
            return "Не удалось открыть музыку. Нужно хотя бы 3 секунды звука."
        folder = Path(__file__).resolve().parent / "custom" / "music"
        temp = folder / "selected.tmp"
        try:
            folder.mkdir(parents=True, exist_ok=True)
            temp.write_bytes(data)
            temp.replace(folder / "selected.audio")
        except OSError:
            return "Не удалось сохранить файл в custom/music"
        self.loops = loops
        self.scene_music(scene)
        if not self.settings.music_enabled:
            return "Трек добавлен. Включите музыку в настройках."
        return "Музыка заменена   •   Три фрагмента готовы"

    def scene_music(self, scene: str) -> None:
        if scene == "defeat":
            self.stop_music()
            return
        if scene in ("game", "menu") and self.available:
            self.sounds["game_over"].stop()
        if not self.loops:
            if scene == "result":
                self.stop_music()
            else:
                self.start_music()
            return
        track = self.loops[scene]
        if self.music is not track:
            if self._music_playing:
                self.music.fadeout(180)
                self._music_playing = False
            self.music = track
        self.start_music()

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
