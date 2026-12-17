"""Игрок: компактный персонаж, лестницы и физика без ударов головой.

Прыжок специально низкий, а балки высоко разнесены. Даже в прыжке
персонаж не достает головой до следующей платформы, поэтому потолок
больше не мешает движению. Балки наклонены, поэтому высота поверхности
под игроком считается через beam.y_at(x).
"""

from __future__ import annotations


import pygame
from presentation import view_class

from level import BEAM_THICKNESS, Beam, Ladder, Level
from settings import WIDTH


class Player(view_class("player", "PlayerView")):
    WIDTH = 22
    HEIGHT = 38
    SPEED = 215.0
    JUMP_SPEED = 505.0
    GRAVITY = 1800.0
    MAX_FALL_SPEED = 900.0
    CLIMB_SPEED = 172.0
    LADDER_SNAP = 20.0

    SKIN = (238, 183, 140)
    SKIN_DARK = (183, 119, 82)
    CAP = (211, 55, 50)
    CAP_DARK = (135, 30, 34)
    OVERALLS = (44, 91, 157)
    OVERALLS_DARK = (27, 54, 105)
    SHIRT = (227, 225, 213)
    BOOT = (81, 49, 34)
    HAIR = (72, 40, 28)
    OUTLINE = (24, 20, 25)

    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y
        self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.climbing = False
        self.jumping = False
        self.ladder: Ladder | None = None
        self.invulnerable = 0.0
        self.stun_timer = 0.0
        self.walk_phase = 0.0
        self.climb_phase = 0.0
        self.time = 0.0
        self.step_timer = 0.0
        self.speed_scale = 1.0
        self.slow_scale = 1.0
        self.events: list[str] = []

    # ------------------------------------------------------------- geometry
    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            round(self.x - self.WIDTH / 2),
            round(self.y - self.HEIGHT),
            self.WIDTH,
            self.HEIGHT,
        )

    @property
    def hitbox(self) -> pygame.Rect:
        return self.rect.inflate(-6, -6)

    @property
    def screen_y(self) -> float:
        return self.y

    def reset(self, x: float, y: float, invulnerable: float = 2.2) -> None:
        self.x = x
        self.y = y
        self.vy = 0.0
        self.climbing = False
        self.jumping = False
        self.ladder = None
        self.on_ground = True
        self.invulnerable = invulnerable
        self.stun_timer = 0.0
        self.speed_scale = 1.0
        self.slow_scale = 1.0
        self.events.clear()

    def stun(self, duration: float) -> None:
        self.stun_timer = max(self.stun_timer, duration)

    # --------------------------------------------------------------- input
    @staticmethod
    def _pressed(keys: pygame.key.ScancodeWrapper, *codes: int) -> bool:
        return any(keys[code] for code in codes)

    def update(
        self,
        dt: float,
        level: Level,
        keys: pygame.key.ScancodeWrapper,
        jump_requested: bool = False,
    ) -> list[str]:
        self.events = []
        self.time += dt
        if self.invulnerable > 0:
            self.invulnerable = max(0.0, self.invulnerable - dt)
        if self.stun_timer > 0:
            self.stun_timer = max(0.0, self.stun_timer - dt)
        can_control = self.stun_timer <= 0

        if self.climbing:
            self._update_climbing(dt, keys, jump_requested and can_control)
            return self.events

        left = can_control and self._pressed(keys, pygame.K_LEFT, pygame.K_a)
        right = can_control and self._pressed(keys, pygame.K_RIGHT, pygame.K_d)
        up = can_control and self._pressed(keys, pygame.K_UP, pygame.K_w)
        down = can_control and self._pressed(keys, pygame.K_DOWN, pygame.K_s)
        jump_requested = jump_requested and can_control
        direction = int(right) - int(left)

        if jump_requested and self.on_ground:
            self.vy = -self.JUMP_SPEED
            self.on_ground = False
            self.jumping = True
            self.events.append("jump")

        # После прыжка с лестницы не цепляемся за неё снова, пока
        # игрок не отпустит «вверх» или не отлетит в сторону.
        if self.ladder and (not up or abs(self.x - self.ladder.x) > self.LADDER_SNAP):
            self.ladder = None
        grab = self.jumping and up and not down and not jump_requested
        if (self.on_ground and (up or down)) or grab:
            ladder = self._ladder_for_entry(level, up, down)
            if ladder is not None:
                self.climbing = True
                self.on_ground = False
                self.jumping = False
                self.vy = 0.0
                self.ladder = ladder
                self.x = ladder.x
                self._update_climbing(dt, keys, jump_requested=False)
                return self.events

        old_x = self.x
        speed = self.SPEED * self.speed_scale * self.slow_scale
        if direction:
            self.facing = direction
            self.x += direction * speed * dt
            self.x = max(self.WIDTH / 2 + 4, min(WIDTH - self.WIDTH / 2 - 4, self.x))
            self.walk_phase += dt * (10.0 + speed * 0.018)
            self.step_timer -= dt
            if self.on_ground and self.step_timer <= 0:
                self.step_timer = 0.31 / max(0.6, self.speed_scale)
                self.events.append("step")
        else:
            self.walk_phase = 0.0
            self.step_timer = min(self.step_timer, 0.08)

        was_ground = self.on_ground
        old_y = self.y
        if self.vy:
            self.on_ground = False

        self._resolve_side_collisions(level, old_x)

        self.vy = min(self.MAX_FALL_SPEED, self.vy + self.GRAVITY * dt)
        self.y += self.vy * dt
        self.on_ground = False

        for beam in level.beams:
            self._resolve_landing(beam, old_y)

        if self.on_ground:
            self.ladder = None
            self.jumping = False
        if self.on_ground and not was_ground and self.vy >= 0:
            self.events.append("land")
        if self.y > level.ground_y + 150:
            self.events.append("fell")
        return self.events

    # ------------------------------------------------------------- ladders
    def _ladder_for_entry(self, level: Level, up: bool, down: bool) -> Ladder | None:
        for ladder in level.ladders:
            if abs(self.x - ladder.x) > self.LADDER_SNAP:
                continue
            if not self.on_ground:
                if ladder is not self.ladder and ladder.top < self.y < ladder.bottom:
                    return ladder
                continue
            if up and abs(self.y - ladder.bottom) <= 3.0:
                return ladder
            if down and abs(self.y - ladder.top) <= 3.0:
                return ladder
        return None

    def _update_climbing(
        self, dt: float, keys: pygame.key.ScancodeWrapper, jump_requested: bool
    ) -> None:
        ladder = self.ladder
        if ladder is None:
            self.climbing = False
            return

        if jump_requested:
            self.climbing = False
            self.jumping = True
            self.vy = -300.0
            self.on_ground = False
            self.events.append("jump")
            return

        up = self.stun_timer <= 0 and self._pressed(keys, pygame.K_UP, pygame.K_w)
        down = self.stun_timer <= 0 and self._pressed(keys, pygame.K_DOWN, pygame.K_s)
        vertical = int(down) - int(up)
        self.x = ladder.x

        if vertical:
            climb_speed = self.CLIMB_SPEED * self.speed_scale * self.slow_scale
            self.y += vertical * climb_speed * dt
            self.climb_phase += dt * (8.0 + climb_speed * 0.012)
            self.step_timer -= dt
            if self.step_timer <= 0:
                self.step_timer = 0.27 / max(0.6, self.speed_scale)
                self.events.append("climb")

            if self.y <= ladder.top:
                self.y = ladder.top
                self.climbing = False
                self.ladder = None
                self.on_ground = True
                self.events.append("land")
            elif self.y >= ladder.bottom:
                self.y = ladder.bottom
                self.climbing = False
                self.ladder = None
                self.on_ground = True
                self.events.append("land")

    # ----------------------------------------------------------- collisions
    def _resolve_side_collisions(self, level: Level, old_x: float) -> None:
        """Боковые удары о торцы балок. Учитывает наклон: высота поверхности
        берётся в точке контакта, поэтому у наклонной балки торец "толще"."""
        half = self.WIDTH / 2
        top = self.y - self.HEIGHT
        bottom = self.y
        for beam in level.beams:
            bx = max(beam.x1, min(beam.x2, self.x))
            beam_top = beam.y_at(bx)
            beam_bottom = beam_top + BEAM_THICKNESS
            if bottom <= beam_top + 1.5 or top >= beam_bottom - 1.5:
                continue
            if old_x + half <= beam.x1 and self.x + half > beam.x1:
                self.x = beam.x1 - half
            elif old_x - half >= beam.x2 and self.x - half < beam.x2:
                self.x = beam.x2 + half

    def _resolve_landing(self, beam: Beam, old_y: float) -> None:
        """Приземление на наклонную балку: поверхность берётся в точке x."""
        left = self.x - self.WIDTH / 2
        right = self.x + self.WIDTH / 2
        if right <= beam.x1 or left >= beam.x2:
            return
        surface_y = beam.y_at(self.x)
        if self.vy >= 0 and old_y <= surface_y + 0.6 and self.y >= surface_y:
            self.y = surface_y
            self.vy = 0.0
            self.on_ground = True
