"""Высокая башня Kong Tower: балки, лестницы, чекпоинты, ловушки и фон.

Балки чередуются: чётные — «выход влево», нечётные — «выход вправо».
Лестницы чередуются по краям перекрытия балок. Последняя ведёт
на левую сторону вершины, напротив Kong.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame
from presentation import view_class

from game_config import GameConfig
from hazards import ChainBall, FlameVent, SlowPuddle, Spikes
from settings import HEIGHT, WIDTH

BEAM_THICKNESS = 12
CATCH_MARGIN = 45.0
MAX_SLANT = 10.0


@dataclass(frozen=True)
class Beam:
    x1: float
    x2: float
    y: float
    slant: float = 0.0
    hat_direction: int = 0
    is_ground: bool = False
    name: str = ""

    @property
    def width(self) -> float:
        return self.x2 - self.x1

    @property
    def center_x(self) -> float:
        return (self.x1 + self.x2) / 2

    @property
    def y_left(self) -> float:
        return self.y - self.slant / 2

    @property
    def y_right(self) -> float:
        return self.y + self.slant / 2

    def y_at(self, x: float) -> float:
        if self.width <= 0:
            return self.y
        ratio = max(0.0, min(1.0, (x - self.x1) / self.width))
        return self.y_left + self.slant * ratio

    @property
    def rect(self) -> pygame.Rect:
        top = min(self.y_left, self.y_right)
        return pygame.Rect(
            round(self.x1), round(top), round(self.width),
            round(BEAM_THICKNESS + abs(self.slant)),
        )


@dataclass(frozen=True)
class Ladder:
    x: float
    top: float
    bottom: float


@dataclass(frozen=True)
class Checkpoint:
    index: int
    x: float
    y: float


class Level(view_class("level", "LevelView")):
    def __init__(self, config: GameConfig) -> None:
        self.config = config
        tower = config.tower
        self.top_y = int(round(tower.top_y))
        self.spacing = max(120, int(round(tower.spacing)))
        self.platform_count = tower.platforms
        self.ground_index = self.platform_count - 1
        self.ground_y = self.top_y + self.spacing * self.ground_index
        self.world_height = int(self.ground_y + 60)
        self.max_camera = max(0, self.world_height - HEIGHT)
        self.meters = 100.0
        self.pixels_per_meter = max(1.0, (self.ground_y - self.top_y) / self.meters)
        self.hazard_density = tower.hazard_density

        self.beams, self.ladders = self._build_tower(tower.seed)
        self.top_beam = self.beams[0]
        self.ground = self.beams[-1]

        # Игрок стартует у подножья первой лестницы.
        self.player_spawn = (self.ladders[-1].x, self.ground.y)

        checkpoint_indices = list(
            range(self.ground_index, 0, -max(1, tower.checkpoint_every))
        )
        if self.ground_index not in checkpoint_indices:
            checkpoint_indices.append(self.ground_index)
        checkpoint_indices = sorted(set(checkpoint_indices), reverse=True)
        self.checkpoints: dict[int, Checkpoint] = {}
        for index in checkpoint_indices:
            beam = self.beams[index]
            x = self.player_spawn[0] if beam.is_ground else beam.center_x
            self.checkpoints[index] = Checkpoint(index, x, beam.y_at(x))
        self.checkpoint_list = [
            self.checkpoints[key] for key in sorted(self.checkpoints, reverse=True)
        ]
        self.start_checkpoint_index = self.ground_index
        self.active_checkpoint_index = self.start_checkpoint_index

        # Kong на правом краю верхней балки; шляпы появляются левее.
        self.kong_x = self.top_beam.x2 - 100.0
        self.kong_feet = self.top_beam.y_at(self.kong_x)
        self.hat_spawn = (
            self.kong_x - 38.0,
            self.top_beam.y_at(self.kong_x - 38.0),
        )
        # Кот между лестницей и точкой броска: шляпы летят навстречу игроку.
        self.goal_x = self.kong_x - 145.0
        self.goal_y = self.top_beam.y_at(self.goal_x)
        self.goal_rect = pygame.Rect(
            round(self.goal_x - 18), round(self.goal_y - 38), 36, 32
        )

        self.spikes: list[Spikes] = []
        self.puddles: list[SlowPuddle] = []
        self.chain_balls: list[ChainBall] = []
        self.flame_vents: list[FlameVent] = []
        if self.hazard_density > 0:
            self._build_hazards(tower.seed)

        if hasattr(self, "_make_background"):
            self._background = self._make_background()
            self._stars = self._make_stars()

    # ------------------------------------------------------------- geometry
    def _build_tower(self, seed: int) -> tuple[list[Beam], list[Ladder]]:
        rng = random.Random(seed)
        beams: list[Beam] = []

        # Верхняя балка — выход влево, чуть уже остальных (Kong справа).
        x1 = rng.uniform(120.0, 160.0)
        x2 = rng.uniform(680.0, 750.0)
        beams.append(
            Beam(x1, x2, self.top_y, slant=-MAX_SLANT,
                 hat_direction=-1, name="top")
        )

        for index in range(1, self.ground_index):
            prev = beams[-1]
            y = self.top_y + index * self.spacing

            if index % 2 == 1:
                # Нечётная: выход вправо, широко тянется вправо.
                x1 = rng.uniform(40.0, 80.0)
                x2 = rng.uniform(650.0, 700.0)
                needed_x1 = prev.x1 - CATCH_MARGIN
                x1 = max(20.0, min(x1, needed_x1))
                beams.append(
                    Beam(x1, x2, y, slant=MAX_SLANT, hat_direction=1,
                         name=f"tier-{index}")
                )
            else:
                # Чётная: выход влево, широко тянется влево.
                x1 = rng.uniform(100.0, 150.0)
                x2 = rng.uniform(680.0, 760.0)
                needed_x2 = prev.x2 + CATCH_MARGIN
                x2 = min(WIDTH - 20.0, max(x2, needed_x2))
                beams.append(
                    Beam(x1, x2, y, slant=-MAX_SLANT, hat_direction=-1,
                         name=f"tier-{index}")
                )

        beams.append(
            Beam(0, WIDTH, self.ground_y, slant=0.0, hat_direction=-1,
                 is_ground=True, name="ground")
        )

        # Лестницы на краях зоны перекрытия, поочерёдно справа/слева.
        ladders: list[Ladder] = []
        for index in range(len(beams) - 1):
            upper = beams[index]
            lower = beams[index + 1]
            overlap_lo = max(upper.x1, lower.x1)
            overlap_hi = min(upper.x2, lower.x2)
            lo = overlap_lo + 30.0
            hi = overlap_hi - 30.0

            if index == 0:
                # Отступ от края разделяет две верхние лестницы слева.
                x = overlap_lo + 155.0
            elif index % 2 == 0:
                # Чётные: правый край перекрытия.
                x = overlap_hi - 55.0
            else:
                # Нечёт: левый край перекрытия.
                x = overlap_lo + 55.0

            if hi <= lo:
                x = (overlap_lo + overlap_hi) / 2
            else:
                x = max(lo, min(hi, x))

            ladders.append(Ladder(x=x, top=upper.y_at(x), bottom=lower.y_at(x)))
        return beams, ladders

    def _build_hazards(self, seed: int) -> None:
        """Размещает ловушки на балках с отступом от обеих лестниц."""
        rng = random.Random(seed + 811)
        checkpoint_indices = set(self.checkpoints)
        for index in range(1, self.ground_index):
            if index in checkpoint_indices:
                continue
            if rng.random() > self.hazard_density:
                continue
            beam = self.beams[index]
            if beam.width < 400:
                continue
            ladder_near = [self.ladders[index - 1].x, self.ladders[index].x]
            margin = 40.0
            left = beam.x1 + margin
            right = beam.x2 - margin
            if right - left < 100:
                continue

            kind = rng.choices(
                ("spikes", "puddle", "chain", "vent"),
                weights=(32, 28, 24, 16),
                k=1,
            )[0]
            extra_width = {"spikes": 58, "puddle": 105, "chain": 42, "vent": 44}[kind]
            x = None
            # 30 попыток — с запасом для широких балок.
            for _ in range(30):
                candidate = rng.uniform(left, right)
                if any(
                    abs(candidate - ladder) < 45 + extra_width / 2
                    for ladder in ladder_near
                ):
                    continue
                x = candidate
                break
            if x is None:
                continue

            surface_y = beam.y_at(x)

            if kind == "spikes":
                width = rng.uniform(46, 82)
                if x - width / 2 < beam.x1 + 16 or x + width / 2 > beam.x2 - 16:
                    continue
                self.spikes.append(Spikes(x, surface_y, width))
            elif kind == "puddle":
                width = rng.uniform(68, 132)
                if x - width / 2 < beam.x1 + 12 or x + width / 2 > beam.x2 - 12:
                    continue
                self.puddles.append(
                    SlowPuddle(x, surface_y, width, rng.uniform(0, math.tau))
                )
            elif kind == "chain":
                self.chain_balls.append(
                    ChainBall(
                        pivot_x=x,
                        pivot_y=surface_y + BEAM_THICKNESS + 2,
                        length=rng.uniform(116, 140),
                        amplitude=rng.uniform(34, 52),
                        speed=rng.uniform(1.0, 1.65),
                        phase=rng.uniform(0, math.tau),
                    )
                )
            else:
                self.flame_vents.append(
                    FlameVent(
                        x=x,
                        y=surface_y,
                        phase=rng.uniform(0, 4.0),
                        period=rng.uniform(3.2, 4.4),
                        active_time=rng.uniform(0.9, 1.35),
                    )
                )

    # ------------------------------------------------------------ querying
    def altitude(self, y: float) -> float:
        ratio = (self.ground_y - y) / max(1.0, self.ground_y - self.top_y)
        return max(0.0, min(self.meters, ratio * self.meters))

    def checkpoint_for_beam(self, index: int) -> Checkpoint | None:
        return self.checkpoints.get(index)

    def beam_index_at(self, x: float, y: float) -> int | None:
        for index, beam in enumerate(self.beams):
            if abs(beam.y_at(x) - y) <= 2.5 and beam.x1 <= x <= beam.x2:
                return index
        return None

    def camera_for_player(self, player_y: float) -> float:
        return max(0.0, min(self.max_camera, player_y - (HEIGHT - 100)))

    def hazard_damage_rects(self, time: float) -> list[pygame.Rect]:
        rects = [spike.rect for spike in self.spikes]
        rects.extend(ball.rect(time) for ball in self.chain_balls)
        rects.extend(vent.rect(time) for vent in self.flame_vents)
        return [rect for rect in rects if rect.width > 0]

    def hazard_slow_at(self, x: float, feet_y: float) -> bool:
        return any(puddle.contains(x, feet_y) for puddle in self.puddles)

    @property
    def hazard_count(self) -> int:
        return (
            len(self.spikes) + len(self.puddles)
            + len(self.chain_balls) + len(self.flame_vents)
        )

    # ------------------------------------------------------------- background
