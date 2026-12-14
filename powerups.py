"""Бонусы: иконки, появление рядом с игроком и отрисовка эффектов.

Способности из конфига:
  * молоток — автоматически уничтожает шляпы;
  * стальные сапоги — позволяют прыгать на шляпы;
  * дополнительная жизнь — сразу добавляет сердце;
  * ускорение — временно повышает скорость;
  * стальная кожа — поглощает один удар.

Балки в башне наклонные, поэтому высота спавна и проверки близости к
ловушкам используют beam.y_at(x), а не плоское beam.y.
"""

from __future__ import annotations

import math
import random

import pygame
from presentation import view_class

from game_config import GameConfig, PowerupDefinition
from level import Beam, Level




# ------------------------------------------------------------------- объекты
class Powerup(view_class("powerups", "PowerupView")):
    def __init__(
        self,
        definition: PowerupDefinition,
        x: float,
        y: float,
        lifetime: float,
        phase: float,
    ) -> None:
        self.definition = definition
        self.x = x
        self.y = y
        self.lifetime = lifetime
        self.age = 0.0
        self.phase = phase
        self.alive = True

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(round(self.x - 18), round(self.y - 39), 36, 39)

    def update(self, dt: float) -> None:
        self.age += dt
        if self.age >= self.lifetime:
            self.alive = False


class PowerupManager(view_class("powerups", "PowerupManagerView")):
    def __init__(self, level: Level, config: GameConfig, rng: random.Random) -> None:
        self.level = level
        self.config = config
        self.rng = rng
        self.items: list[Powerup] = []
        self.spawn_timer = 4.5
        self.spawned: list[Powerup] = []

    def reset(self) -> None:
        self.items.clear()
        self.spawned.clear()
        self.spawn_timer = 4.5

    def _choose_definition(self) -> PowerupDefinition:
        weights = [max(1, item.weight) for item in self.config.powerups]
        return self.rng.choices(self.config.powerups, weights=weights, k=1)[0]

    def _spawn_near_player(self, player_x: float, player_y: float) -> None:
        spawn = self.config.spawn
        candidates = [
            beam
            for beam in self.level.beams
            if not beam.is_ground and abs(beam.y - player_y) <= spawn.vertical_range
        ]
        if not candidates:
            candidates = sorted(
                (beam for beam in self.level.beams if not beam.is_ground),
                key=lambda beam: abs(beam.y - player_y),
            )[:2]
        self.rng.shuffle(candidates)
        for beam in candidates:
            margin = 55
            left = max(beam.x1 + margin, player_x - spawn.horizontal_range)
            right = min(beam.x2 - margin, player_x + spawn.horizontal_range)
            if right - left < 32:
                continue
            for _ in range(18):
                x = self.rng.uniform(left, right)
                surface_y = beam.y_at(x)
                # Не ставим два подарка почти в одну точку (учитываем наклон).
                if any(
                    abs(item.y - beam.y_at(item.x)) < 4
                    and abs(item.x - x) < 80
                    for item in self.items
                ):
                    continue
                if self._near_hazard(beam, x):
                    continue
                definition = self._choose_definition()
                item = Powerup(
                    definition=definition,
                    x=x,
                    y=surface_y,
                    lifetime=spawn.lifetime,
                    phase=self.rng.uniform(0, math.tau),
                )
                self.items.append(item)
                self.spawned.append(item)
                return

    def _near_hazard(self, beam: Beam, x: float) -> bool:
        """Проверяет близость к ловушкам на этой балке с учётом наклона."""
        if any(
            abs(spike.y - beam.y_at(spike.x)) < 2
            and abs(x - spike.x) < spike.width / 2 + 30
            for spike in self.level.spikes
        ):
            return True
        if any(
            abs(puddle.y - beam.y_at(puddle.x)) < 2
            and abs(x - puddle.x) < puddle.width / 2 + 26
            for puddle in self.level.puddles
        ):
            return True
        if any(
            abs(vent.y - beam.y_at(vent.x)) < 2
            and abs(x - vent.x) < 40
            for vent in self.level.flame_vents
        ):
            return True
        if any(
            abs(ball.pivot_y - (beam.y_at(ball.pivot_x) + 14)) < 6
            and abs(x - ball.pivot_x) < 46
            for ball in self.level.chain_balls
        ):
            return True
        return any(
            abs(ladder.x - x) < 34
            and (
                abs(ladder.top - beam.y_at(ladder.x)) < 4
                or abs(ladder.bottom - beam.y_at(ladder.x)) < 4
            )
            for ladder in self.level.ladders
        )

    def update(self, dt: float, player_x: float, player_y: float) -> None:
        self.spawned = []
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self._spawn_near_player(player_x, player_y)
            self.spawn_timer = self.rng.uniform(
                self.config.spawn.interval_min, self.config.spawn.interval_max
            )
        for item in list(self.items):
            item.update(dt)
            if not item.alive:
                self.items.remove(item)

    def collect(self, player_rect: pygame.Rect) -> list[PowerupDefinition]:
        collected: list[PowerupDefinition] = []
        for item in list(self.items):
            if item.rect.colliderect(player_rect):
                collected.append(item.definition)
                self.items.remove(item)
                item.alive = False
        return collected
