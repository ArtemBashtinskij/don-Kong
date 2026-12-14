"""Ловушки башни и следы от особых шляп.

Статические ловушки создаются уровнем: шипы, замедляющие лужи, качающиеся
шары на цепях и огненные форсунки. Динамические следы оставляют горящая и
склизкая шляпы; они живут несколько секунд и исчезают.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame
from presentation import view_class


@dataclass(frozen=True)
class Spikes(view_class("hazards", "SpikesView")):
    x: float
    y: float
    width: float

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            round(self.x - self.width / 2),
            round(self.y - 14),
            round(self.width),
            14,
        )


@dataclass(frozen=True)
class SlowPuddle(view_class("hazards", "SlowPuddleView")):
    x: float
    y: float
    width: float
    phase: float

    def contains(self, x: float, feet_y: float) -> bool:
        return abs(feet_y - self.y) <= 8 and abs(x - self.x) <= self.width / 2


@dataclass(frozen=True)
class ChainBall(view_class("hazards", "ChainBallView")):
    pivot_x: float
    pivot_y: float
    length: float
    amplitude: float
    speed: float
    phase: float
    radius: int = 18

    def angle(self, time: float) -> float:
        return math.radians(self.amplitude) * math.sin(time * self.speed + self.phase)

    def center(self, time: float) -> tuple[float, float]:
        angle = self.angle(time)
        return (
            self.pivot_x + math.sin(angle) * self.length,
            self.pivot_y + math.cos(angle) * self.length,
        )

    def rect(self, time: float) -> pygame.Rect:
        x, y = self.center(time)
        size = self.radius * 2
        return pygame.Rect(round(x - self.radius), round(y - self.radius), size, size)


@dataclass(frozen=True)
class FlameVent(view_class("hazards", "FlameVentView")):
    x: float
    y: float
    phase: float
    period: float = 3.6
    active_time: float = 1.15

    def is_active(self, time: float) -> bool:
        return ((time + self.phase) % self.period) < self.active_time

    def rect(self, time: float) -> pygame.Rect:
        if not self.is_active(time):
            return pygame.Rect(0, 0, 0, 0)
        return pygame.Rect(round(self.x - 13), round(self.y - 50), 26, 50)


# --------------------------------------------------------------- следы шляп
@dataclass
class FireTrail(view_class("hazards", "FireTrailView")):
    x: float
    y: float
    lifetime: float
    phase: float
    age: float = 0.0

    @property
    def alive(self) -> bool:
        return self.age < self.lifetime

    @property
    def damage_rect(self) -> pygame.Rect:
        return pygame.Rect(round(self.x - 11), round(self.y - 20), 22, 20)

    def update(self, dt: float) -> None:
        self.age += dt


@dataclass
class SlimeTrail(view_class("hazards", "SlimeTrailView")):
    x: float
    y: float
    lifetime: float
    phase: float
    age: float = 0.0

    @property
    def alive(self) -> bool:
        return self.age < self.lifetime

    def contains(self, x: float, feet_y: float) -> bool:
        return self.alive and abs(feet_y - self.y) <= 9 and abs(x - self.x) <= 19

    def update(self, dt: float) -> None:
        self.age += dt


class TrailManager(view_class("hazards", "TrailManagerView")):
    """Огненные и склизкие следы, оставленные шляпами."""

    def __init__(self) -> None:
        self.fires: list[FireTrail] = []
        self.slimes: list[SlimeTrail] = []

    def reset(self) -> None:
        self.fires.clear()
        self.slimes.clear()

    def add_fire(self, x: float, y: float, lifetime: float, phase: float) -> None:
        if len(self.fires) < 80:
            self.fires.append(FireTrail(x, y, lifetime, phase))

    def add_slime(self, x: float, y: float, lifetime: float, phase: float) -> None:
        if len(self.slimes) < 60:
            self.slimes.append(SlimeTrail(x, y, lifetime, phase))

    def update(self, dt: float) -> None:
        for fire in self.fires:
            fire.update(dt)
        self.fires = [fire for fire in self.fires if fire.alive]
        for slime in self.slimes:
            slime.update(dt)
        self.slimes = [slime for slime in self.slimes if slime.alive]

    def fire_rects(self) -> list[pygame.Rect]:
        return [fire.damage_rect for fire in self.fires if fire.alive]

    def slows_at(self, x: float, feet_y: float) -> bool:
        return any(slime.contains(x, feet_y) for slime in self.slimes)
