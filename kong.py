"""Don Kong: загрузка и анимация готовых спрайтов.

Используются все кадры из sprites/Kong. Kong умеет смеяться, злиться
и топать в момент броска шляпы.
"""

from __future__ import annotations

import math

import pygame

from assets import load_kong_sprite
from settings import HEIGHT

FRAME_FILES = {
    "idle": "idle.png",
    "front": "48x36 don kong (frontview+smile).png",
    "smile": "don_kong_smile.png",
    "angry": "don_kong_angry.png",
    "left": "don_kong_left).png",
    "right": "don_kong_right).png",
    "stomp_l": "don_kong_stompL).png",
    "stomp_r": "don_kong_stompR).png",
}

IDLE_SEQUENCE = (
    ("idle", 1.15),
    ("front", 0.55),
    ("smile", 0.85),
    ("front", 0.45),
    ("idle", 0.95),
    ("left", 0.13),
    ("front", 0.12),
    ("right", 0.13),
    ("idle", 0.9),
)
THROW_SEQUENCE = (
    ("angry", 0.09),
    ("stomp_r", 0.11),
    ("stomp_l", 0.11),
    ("angry", 0.14),
    ("smile", 0.30),
)
ANGRY_SEQUENCE = (
    ("angry", 0.18),
    ("stomp_r", 0.11),
    ("stomp_l", 0.11),
    ("angry", 0.18),
    ("stomp_l", 0.11),
    ("stomp_r", 0.11),
)
LAUGH_SEQUENCE = (
    ("smile", 0.18),
    ("front", 0.12),
    ("left", 0.09),
    ("smile", 0.18),
    ("front", 0.12),
    ("right", 0.09),
)


class Kong:
    SCALE = 3

    def __init__(self, x: float, feet_y: float) -> None:
        self.x = x
        self.feet_y = feet_y
        self.frames = {
            name: load_kong_sprite(filename, self.SCALE)
            for name, filename in FRAME_FILES.items()
        }
        self.state = "idle"
        self.state_time = 0.0
        self.idle_time = 0.0
        self.throw_count = 0
        self._laughing = False

    @property
    def width(self) -> int:
        return self.frames["idle"].get_width()

    @property
    def height(self) -> int:
        return self.frames["idle"].get_height()

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            round(self.x - self.width / 2),
            round(self.feet_y - self.height),
            self.width,
            self.height,
        )

    # ------------------------------------------------------------- animation
    def begin_throw(self) -> None:
        if self._laughing:
            return
        self.state = "throw"
        self.state_time = 0.0
        self.throw_count += 1

    def set_angry(self) -> None:
        self._laughing = False
        self.state = "angry"
        self.state_time = 0.0

    def set_laughing(self) -> None:
        self._laughing = True
        self.state = "laugh"
        self.state_time = 0.0

    def stop_laughing(self) -> None:
        if self._laughing:
            self._laughing = False
            self.state = "idle"
            self.state_time = 0.0

    def reset(self) -> None:
        self.state = "idle"
        self.state_time = 0.0
        self.idle_time = 0.0
        self.throw_count = 0
        self._laughing = False

    def _sequence(self) -> tuple[tuple[str, float], ...]:
        if self.state == "throw":
            return THROW_SEQUENCE
        if self.state == "laugh":
            return LAUGH_SEQUENCE
        if self.state == "angry":
            return ANGRY_SEQUENCE
        return IDLE_SEQUENCE

    def update(self, dt: float) -> None:
        self.state_time += dt
        self.idle_time += dt
        sequence = self._sequence()
        if self.state in {"throw", "angry"} and self.state_time >= sum(
            duration for _, duration in sequence
        ):
            self.state = "idle"
            self.state_time = 0.0

    def _current_frame(self) -> str:
        sequence = self._sequence()
        total = sum(duration for _, duration in sequence)
        cursor = self.state_time % max(0.001, total)
        for name, duration in sequence:
            if cursor < duration:
                return name
            cursor -= duration
        return sequence[-1][0]

    # -------------------------------------------------------------- drawing
    def draw(self, surface: pygame.Surface, camera_y: float = 0.0) -> None:
        feet = round(self.feet_y - camera_y)
        if feet < -self.height - 80 or feet > HEIGHT + self.height + 80:
            return

        sprite = self.frames[self._current_frame()]
        center_x = round(self.x)

        halo = pygame.Surface((190, 150), pygame.SRCALPHA)
        pulse = 0.5 + 0.5 * math.sin(self.idle_time * 1.8)
        pygame.draw.ellipse(halo, (232, 162, 79, int(18 + pulse * 12)), (20, 18, 150, 115))
        surface.blit(halo, (center_x - 95, feet - 124))

        shadow = pygame.Surface((118, 18), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 105), shadow.get_rect())
        surface.blit(shadow, (center_x - 59, feet - 10))

        sway = math.sin(self.idle_time * 2.1) * 1.4
        bounce = 0.0
        if self.state == "throw":
            sway += math.sin(min(self.state_time, 0.7) * 18.0) * 3.5
        if self.state == "laugh":
            bounce = -abs(math.sin(self.state_time * 14.0)) * 5.0
        rect = sprite.get_rect(midbottom=(round(center_x + sway), round(feet + bounce)))
        surface.blit(sprite, rect)

        if self.state in {"throw", "angry"}:
            frame_time = self.state_time
            for offset, threshold in ((-28, 0.1), (28, 0.22)):
                if frame_time >= threshold:
                    progress = min(1.0, (frame_time - threshold) / 0.55)
                    alpha = int(150 * (1.0 - progress))
                    puff = pygame.Surface((22, 12), pygame.SRCALPHA)
                    pygame.draw.ellipse(puff, (206, 172, 123, alpha), puff.get_rect())
                    surface.blit(puff, (center_x + offset - 9, feet - 7 - progress * 8))
