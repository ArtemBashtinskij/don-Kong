"""Шляпы: конфигурируемая внешность, формы, особые эффекты и спуск по башне."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

import pygame
from presentation import view_class

from game_config import HatDefinition
from level import Beam, Level
from settings import HEIGHT, WIDTH, Settings

if TYPE_CHECKING:  # pragma: no cover
    from game_config import GameConfig

GRAVITY = 1250.0
HOP_SPEED = 370.0

SHAPE_NAMES = {
    "normal": "Обычная",
    "double": "Двойная",
    "ghost": "Призрачная",
    "jumping": "Прыгающая",
}

EFFECT_NAMES = {
    "normal": "обычная",
    "death": "смерть",
    "glitch": "глюк",
    "fire": "огонь",
    "slime": "слизь",
    "electric": "электро",
}


class Hat(view_class("hats", "HatView")):
    WIDTH = 38
    HEIGHT = 22
    SHAPE_WIDTHS = {"normal": 38, "double": 57, "ghost": 34, "jumping": 38}

    def __init__(
        self,
        hat_id: int,
        x: float,
        y: float,
        beam: Beam,
        direction: int,
        speed: float,
        definition: HatDefinition,
        shape: str = "normal",
    ) -> None:
        self.hat_id = hat_id
        self.x = float(x)
        self.y = float(y)
        self.beam = beam
        self.direction = 1 if direction >= 0 else -1
        self.speed = speed
        self.definition = definition
        self.shape = shape if shape in SHAPE_NAMES else "normal"
        self.width = self.SHAPE_WIDTHS[self.shape]
        self.state = "walking"
        self.vy = 0.0
        self.vx = 0.0
        self.rotation = 0.0
        self.time = random.uniform(0.0, 10.0)
        self.alive = True
        self.escaped = False
        self.events: list[str] = []
        self.lift = 0.0
        self.hop_vy = 0.0
        self.hop_timer = random.uniform(0.8, 2.1)
        self.hop_count = 0
        self.trail_timer = random.uniform(0.0, max(0.08, definition.trail_interval))
        self.glitch_seed = random.uniform(0, 100.0)

    @property
    def hitbox(self) -> pygame.Rect:
        return pygame.Rect(
            round(self.x - self.width / 2),
            round(self.y - self.lift - 19),
            round(self.width),
            18,
        )

    @property
    def is_airborne_hop(self) -> bool:
        return self.shape == "jumping" and self.lift > 28.0

    def update(self, dt: float, level: Level) -> None:
        self.events = []
        self.time += dt
        self._update_hop(dt)

        if self.state == "walking":
            self.x += self.direction * self.speed * dt
            self._bounce_off_screen_edge()
            # Шляпа следует наклону балки.
            self.y = self.beam.y_at(self.x)
            self._leave_trail(dt)
            if not self.beam.is_ground:
                if self.x < self.beam.x1 or self.x > self.beam.x2:
                    self.state = "falling"
                    edge_x = max(self.beam.x1, min(self.beam.x2, self.x))
                    self.y = self.beam.y_at(edge_x)
                    self.vy = 55.0
                    self.vx = self.direction * self.speed * 0.22
                    self.rotation = 0.0
                    self.lift = 0.0
                    self.events.append("fall")
            return

        old_bottom = self.y
        self.vy = min(720.0, self.vy + GRAVITY * dt)
        self.x += self.vx * dt
        if self.x < self.width / 2 + 4:
            self.x = self.width / 2 + 4
            self.vx = abs(self.vx)
            self.direction = 1
        elif self.x > WIDTH - self.width / 2 - 4:
            self.x = WIDTH - self.width / 2 - 4
            self.vx = -abs(self.vx)
            self.direction = -1
        self._bounce_off_screen_edge()
        self.y += self.vy * dt
        self.rotation += self.direction * 430.0 * dt
        self.lift = 0.0

        for beam in sorted(level.beams, key=lambda item: item.y):
            if beam is self.beam:
                continue
            surface_y = beam.y_at(self.x)
            if not (old_bottom <= surface_y + 0.5 and self.y >= surface_y):
                continue
            if not (beam.x1 + 18 <= self.x <= beam.x2 - 18):
                continue
            self._land(beam)
            break

        if self.y > level.ground_y + 80:
            self.alive = False

    def _bounce_off_screen_edge(self) -> None:
        margin = self.width / 2 + 5
        if self.x < margin:
            self.x = margin
            self.direction = 1
            self.events.append("bounce")
        elif self.x > WIDTH - margin:
            self.x = WIDTH - margin
            self.direction = -1
            self.events.append("bounce")

    def _update_hop(self, dt: float) -> None:
        if self.state != "walking" or self.shape != "jumping":
            self.lift = 0.0
            self.hop_vy = 0.0
            return
        if self.lift > 0.0 or self.hop_vy < 0.0:
            self.hop_vy += GRAVITY * dt
            self.lift -= self.hop_vy * dt
            if self.lift <= 0.0:
                self.lift = 0.0
                self.hop_vy = 0.0
                self.events.append("hop_land")
            return
        self.hop_timer -= dt
        if self.hop_timer <= 0.0:
            self.hop_vy = -HOP_SPEED
            self.hop_timer = random.uniform(1.2, 2.9)
            self.hop_count += 1
            self.events.append("hop")

    def _leave_trail(self, dt: float) -> None:
        if self.definition.effect not in {"fire", "slime"}:
            return
        self.trail_timer -= dt
        if self.trail_timer > 0.0:
            return
        self.trail_timer = self.definition.trail_interval
        event = "fire_trail" if self.definition.effect == "fire" else "slime_trail"
        self.events.append(event)

    def _land(self, beam: Beam) -> None:
        self.y = beam.y_at(self.x)
        self.beam = beam
        self.state = "walking"
        self.vy = 0.0
        self.vx = 0.0
        self.rotation = 0.0
        self.lift = 0.0
        if beam.hat_direction:
            self.direction = 1 if beam.hat_direction > 0 else -1
        self.events.append("land")


class HatManager(view_class("hats", "HatManagerView")):
    """Создает шляпы по таймеру и ведет их вниз по маршруту."""

    def __init__(self, level: Level, settings: Settings, config: GameConfig) -> None:
        self.level = level
        self.settings = settings
        self.config = config
        self.hats: list[Hat] = []
        data = settings.difficulty_data
        self.spawn_interval = float(data["spawn_interval"])
        self.speed = float(data["hat_speed"])
        self.timer = 2.2
        self.variant_index = 0
        self.spawn_enabled = True
        self.next_id = 1
        self.rng = random.Random(303)

        self.spawned: Hat | None = None
        self.landed: list[Hat] = []
        self.finished: list[Hat] = []
        self.events: list[tuple[str, Hat]] = []

    def reset(self) -> None:
        self.hats.clear()
        self.timer = 2.2
        self.variant_index = 0
        self.next_id = 1
        self.spawned = None
        self.landed.clear()
        self.finished.clear()
        self.events.clear()

    def clear(self) -> None:
        self.hats.clear()

    def remove(self, hat: Hat) -> None:
        hat.alive = False
        if hat in self.hats:
            self.hats.remove(hat)

    def _choose_shape(self) -> str:
        if not self.config.hat_shapes:
            return "normal"
        return self.rng.choices(
            self.config.hat_shapes,
            weights=self.config.hat_shape_weights,
            k=1,
        )[0]

    def spawn(
        self,
        x: float | None = None,
        y: float | None = None,
        beam: Beam | None = None,
        *,
        shape: str | None = None,
        definition: HatDefinition | None = None,
    ) -> Hat:
        if definition is None:
            definition = self.config.hats[self.variant_index % len(self.config.hats)]
            self.variant_index += 1
        beam = beam or self.level.top_beam
        if x is None or y is None:
            x, y = self.level.hat_spawn
        speed = self.speed * definition.speed * self.rng.uniform(0.94, 1.07)
        hat = Hat(
            hat_id=self.next_id,
            x=x,
            y=y,
            beam=beam,
            direction=beam.hat_direction or 1,
            speed=speed,
            definition=definition,
            shape=shape or self._choose_shape(),
        )
        self.next_id += 1
        self.hats.append(hat)
        return hat

    def seed(self, count: int = 9) -> None:
        upper = max(2, self.level.platform_count - 2)
        indices = sorted({
            max(2, min(upper, 2 + round(index * (upper - 2) / max(1, count - 1))))
            for index in range(count)
        })
        for index in indices:
            beam = self.level.beams[index]
            if beam.is_ground:
                continue
            x = self.rng.uniform(beam.x1 + 70, beam.x2 - 70)
            self.spawn(x=x, y=beam.y_at(x), beam=beam)

    def update_intro(self, dt: float) -> None:
        for hat in list(self.hats):
            hat.update(dt, self.level)
            hat.events.clear()
            self._remove_dead(hat)
        self._resolve_contacts(silent=True)

    def update(self, dt: float, camera_y: float = 0.0) -> None:
        self.spawned = None
        self.landed = []
        self.finished = []
        self.events = []

        if self.spawn_enabled:
            self.timer -= dt
            if self.timer <= 0.0:
                self.spawned = self.spawn()
                self.timer = self.spawn_interval * self.rng.uniform(0.86, 1.14)

        for hat in list(self.hats):
            hat.update(dt, self.level)
            for event in hat.events:
                self.events.append((event, hat))
            if "land" in hat.events:
                self.landed.append(hat)
            hat.events.clear()
            if hat.y > camera_y + HEIGHT + 420:
                hat.alive = False
            self._remove_dead(hat)

        self._resolve_contacts()

    def _resolve_contacts(self, silent: bool = False) -> None:
        """Упругий обмен скоростями вдоль балки, без влияния на высоту прыжка."""
        max_width = max(Hat.SHAPE_WIDTHS.values())
        ordered = sorted((h for h in self.hats if h.alive), key=lambda h: h.x)
        # Повторные проходы распределяют сдвиг в группе из нескольких шляп.
        for _ in range(6):
            touched = False
            for index, a in enumerate(ordered):
                for b in ordered[index + 1:]:
                    if b.x - a.x > max_width:
                        break
                    if a.state != b.state or a.beam is not b.beam:
                        continue
                    if abs((a.y - a.lift) - (b.y - b.lift)) >= 18:
                        continue
                    gap = (a.width + b.width) / 2
                    if b.x - a.x >= gap:
                        continue
                    touched = True
                    lo, hi = a.width / 2 + 5, WIDTH - b.width / 2 - 5
                    walking = a.state == "walking"
                    if walking and not a.beam.is_ground:
                        lo, hi = max(lo, a.beam.x1), min(hi, a.beam.x2)
                    a.x = max(lo, min(hi - gap, (a.x + b.x - gap) / 2))
                    b.x = a.x + gap
                    if walking:
                        a.y, b.y = a.beam.y_at(a.x), b.beam.y_at(b.x)
                        if a.speed * a.direction <= b.speed * b.direction:
                            continue
                        a.speed, b.speed = b.speed, a.speed
                    else:
                        if a.vx <= b.vx:
                            continue
                        a.vx, b.vx = b.vx, a.vx
                    a.direction, b.direction = b.direction, a.direction
                    if not silent:
                        self.events.append(("bounce", a))
            if not touched:
                break

    def _remove_dead(self, hat: Hat) -> None:
        if hat.alive:
            return
        if hat in self.hats:
            self.hats.remove(hat)
        if hat.escaped:
            self.finished.append(hat)


    def collides(self, player_rect: pygame.Rect) -> Hat | None:
        for hat in self.hats:
            if hat.alive and hat.hitbox.colliderect(player_rect):
                return hat
        return None
