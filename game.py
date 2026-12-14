"""Игровая сцена: высокая башня, камера, шляпы, бонусы и чекпоинты."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame
from presentation import view_class

from audio import Audio
from game_config import GameConfig, PowerupDefinition
from hats import Hat, HatManager
from hazards import TrailManager
from presentation import animator
from level import Level
from player import Player
from powerups import PowerupManager
from settings import START_LIVES, Settings


@dataclass
class Particle(view_class("game", "ParticleView")):
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: tuple[int, int, int]
    size: float
    gravity: float = 300.0
    drag: float = 1.4

    def update(self, dt: float) -> None:
        self.life -= dt
        self.vy += self.gravity * dt
        self.vx *= max(0.0, 1.0 - self.drag * dt)
        self.x += self.vx * dt
        self.y += self.vy * dt


@dataclass
class FloatingText(view_class("game", "FloatingTextView")):
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    life: float = 1.1
    max_life: float = 1.1

    def update(self, dt: float) -> None:
        self.life -= dt
        self.y -= 28.0 * dt


class Game(view_class("game", "GameView")):
    def __init__(self, settings: Settings, audio: Audio, config: GameConfig) -> None:
        self.settings = settings
        self.audio = audio
        self.config = config
        self.level = Level(config)
        self.kong = animator(self.level.kong_x, self.level.kong_feet)
        self.player = Player(*self.level.player_spawn)
        self.hats = HatManager(self.level, settings, config)
        self.rng = random.Random(101)
        self.powerups = PowerupManager(self.level, config, self.rng)
        self.trails = TrailManager()
        self.particles: list[Particle] = []
        self.texts: list[FloatingText] = []

        self.state = "intro"
        self.intro_time = 0.0
        self.camera_y = 0.0
        self.lives = 3
        self.score_points = 0
        self.elapsed = 0.0
        self.hit_flash = 0.0
        self.goal_flash = 0.0
        self.effects: dict[str, float] = {}
        self.hammer_cooldown = 0.0
        self.hammer_swing = 0.0
        self.jump_requested = False
        self.jumped_hats: set[int] = set()
        self.under_jumped: set[tuple[int, int]] = set()
        self.hats_destroyed = 0
        self.hats_jumped = 0
        self.damage_taken = 0
        self.previous_player_bottom = self.player.y
        self.start_new_game()

    # ------------------------------------------------------------- lifecycle
    @property
    def score(self) -> int:
        return self.score_points

    def start_new_game(self) -> None:
        self.lives = START_LIVES
        self.score_points = 0
        self.elapsed = 0.0
        self.intro_time = 0.0
        self.camera_y = 0.0
        self.hit_flash = 0.0
        self.goal_flash = 0.0
        self.effects.clear()
        self.hammer_cooldown = 0.0
        self.hammer_swing = 0.0
        self.jump_requested = False
        self.jump_origin: tuple[float, float] | None = None
        self.cleared_hazard: pygame.Rect | None = None
        self.jumped_hats.clear()
        self.under_jumped.clear()
        self.hats_destroyed = 0
        self.hats_jumped = 0
        self.damage_taken = 0
        self.state = "intro"
        self.particles.clear()
        self.texts.clear()
        self.trails.reset()

        self.level.active_checkpoint_index = self.level.start_checkpoint_index
        self.player.reset(*self.level.player_spawn, invulnerable=0.0)
        self.player.speed_scale = 1.0
        self.previous_player_bottom = self.player.y
        self.kong.reset()
        self.kong.set_laughing()
        self.hats.reset()
        self.hats.spawn_enabled = False
        self.hats.seed(10)
        self.powerups.reset()

        self.audio.start_music()
        self.audio.play("laugh")

    def handle_event(self, event: pygame.event.Event) -> None:
        if (
            event.type == pygame.KEYDOWN
            and self.state == "playing"
            and event.key in (pygame.K_SPACE, pygame.K_x, pygame.K_z)
        ):
            self.jump_requested = True

    # --------------------------------------------------------------- effects
    def _clear_effects(self) -> None:
        self.effects.clear()
        self.player.speed_scale = 1.0
        self.hammer_swing = 0.0
        self.hammer_cooldown = 0.0

    def apply_powerup(self, definition: PowerupDefinition) -> None:
        self.audio.play("powerup")
        if definition.key == "extra_life":
            self.lives = min(9, self.lives + 1)
            self._add_text(self.player.x, self.player.y - 52, "+1 ЖИЗНЬ", (255, 158, 160))
        else:
            duration = max(0.1, definition.duration)
            self.effects[definition.key] = max(
                self.effects.get(definition.key, 0.0), duration
            )
            self._add_text(
                self.player.x,
                self.player.y - 50,
                definition.name.upper(),
                definition.color,
            )
        self._add_particles(
            self.player.x,
            self.player.y - 22,
            count=16,
            colors=(definition.color, (255, 244, 205), (251, 213, 122)),
            speed=145,
            gravity=140,
            size=3.5,
        )
        self.player.speed_scale = 1.38 if "speed" in self.effects else 1.0

    def _update_effects(self, dt: float) -> None:
        for key in list(self.effects):
            self.effects[key] -= dt
            if self.effects[key] <= 0:
                del self.effects[key]
                if key == "speed":
                    self.player.speed_scale = 1.0
                self._add_text(
                    self.player.x,
                    self.player.y - 48,
                    f"{self.config.powerup(key).name.upper()} закончился",
                    (181, 173, 159),
                )
        self.player.speed_scale = 1.38 if "speed" in self.effects else 1.0

        if "hammer" in self.effects:
            self.hammer_cooldown -= dt
            self.hammer_swing = max(0.0, self.hammer_swing - dt)
            if self.hammer_cooldown <= 0:
                self.hammer_cooldown = 0.35
                self.hammer_swing = 0.22
                self.audio.play("hammer")
                self._hammer_attack()
        else:
            self.hammer_cooldown = 0.0
            self.hammer_swing = 0.0

    # ---------------------------------------------------------------- update
    def update(self, dt: float, keys: pygame.key.ScancodeWrapper) -> None:
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.goal_flash = max(0.0, self.goal_flash - dt)
        self._update_particles(dt)
        self._update_texts(dt)

        if self.state == "intro":
            self._update_intro(dt)
            return
        if self.state != "playing":
            self.kong.update(dt)
            return

        self.elapsed += dt
        self._update_effects(dt)
        self.trails.update(dt)
        self.player.slow_scale = self._slow_factor_at_player()
        self.previous_player_bottom = self.player.y
        previous_x = self.player.x
        events = self.player.update(dt, self.level, keys, self.jump_requested)
        self.jump_requested = False
        if "jump" in events:
            self.jump_origin = (previous_x, self.previous_player_bottom)
            self.cleared_hazard = None
        self._handle_player_events(events)

        self._activate_checkpoint()
        self._handle_hazards()
        if self.state != "playing":
            self.kong.update(dt)
            return

        self.powerups.update(dt, self.player.x, self.player.y)
        self._collect_powerups()
        self.hats.update(dt, self.camera_y)
        self._handle_hat_spawn()
        self._handle_hat_events()
        self._handle_hat_collisions()
        if self.state != "playing":
            self.kong.update(dt)
            return
        self._score_hazard_jump(previous_x, "land" in events)
        self._score_jump_overs()
        self._score_under_hats()
        self.kong.update(dt)
        self._update_camera(dt)

        if self.player.hitbox.colliderect(self.level.goal_rect):
            self._win()

    def _update_intro(self, dt: float) -> None:
        self.intro_time += dt
        camera = self.config.camera
        final_camera = self.level.camera_for_player(self.player.y)

        if self.intro_time <= camera.intro_hold:
            self.camera_y = 0.0
        else:
            progress = min(
                1.0,
                (self.intro_time - camera.intro_hold) / max(0.1, camera.intro_descent),
            )
            eased = progress * progress * (3.0 - 2.0 * progress)
            self.camera_y = final_camera * eased

        # Во время спуска Kong смеётся, а шляпы уже живут на балках.
        self.kong.update(dt)
        self.hats.update_intro(dt)

        if self.intro_time >= camera.intro_hold + camera.intro_descent:
            self.camera_y = final_camera
            self.state = "playing"
            self.kong.stop_laughing()
            self.hats.spawn_enabled = True
            self.player.invulnerable = 1.2
            self._add_text(
                self.player.x,
                self.player.y - 58,
                "ВПЕРЁД!",
                (255, 220, 132),
            )

    def _handle_player_events(self, events: list[str]) -> None:
        for event in events:
            if event == "jump":
                self.audio.play("jump")
            elif event == "step":
                self.audio.play("move")
            elif event == "climb":
                self.audio.play("climb")
            elif event == "land":
                self.audio.play("land")

    def _handle_hat_spawn(self) -> None:
        if self.hats.spawned is not None:
            self.kong.begin_throw()
            self.audio.play("throw")
            self._add_particles(
                self.level.hat_spawn[0],
                self.level.hat_spawn[1] - 20,
                count=5,
                colors=((245, 191, 96), (224, 161, 79), (255, 225, 145)),
                speed=60,
                gravity=120,
            )

    def _handle_hat_events(self) -> None:
        for event, hat in self.hats.events:
            if event == "land":
                self.audio.play("hat_land")
                self._add_dust(hat.x, hat.y, 4)
            elif event in {"bounce", "hop_land"}:
                self._add_dust(hat.x, hat.y, 2)
            elif event == "fire_trail":
                self.trails.add_fire(
                    hat.x,
                    hat.y,
                    hat.definition.trail_lifetime,
                    self.elapsed + hat.time,
                )
            elif event == "slime_trail":
                self.trails.add_slime(
                    hat.x,
                    hat.y,
                    hat.definition.trail_lifetime,
                    self.elapsed + hat.time,
                )

    def _slow_factor_at_player(self) -> float:
        if not self.player.on_ground:
            return 1.0
        if self.level.hazard_slow_at(self.player.x, self.player.y):
            return 0.48
        if self.trails.slows_at(self.player.x, self.player.y):
            return 0.58
        return 1.0

    def _score_hazard_jump(self, previous_x: float, landed: bool) -> None:
        if self.jump_origin is None:
            return
        player = self.player
        start_x, start_y = self.jump_origin
        if landed:
            self.jump_origin = None
            rect = self.cleared_hazard
            if rect is None or abs(player.y - rect.bottom) > 24:
                return
            if ((start_x < rect.left and player.hitbox.left >= rect.right)
                    or (start_x > rect.right and player.hitbox.right <= rect.left)):
                points = self.config.jump_over_hat_score
                self.score_points += points
                self._add_text(player.x, player.y - 54, f"ПРЫЖОК +{points}", (255, 209, 107))
                self.audio.play("select")
            return
        if not player.jumping or player.climbing:
            self.jump_origin = None
            return

        # Запоминаем переход над центром активной ловушки на том же ярусе.
        # Награда одна за прыжок, даже если огненные следы перекрываются.
        time = self.intro_time + self.elapsed
        rects = [spike.rect for spike in self.level.spikes]
        rects.extend(vent.rect(time) for vent in self.level.flame_vents)
        rects.extend(self.trails.fire_rects())
        hitbox = player.hitbox
        for rect in rects:
            if not rect or abs(start_y - rect.bottom) > 24:
                continue
            if hitbox.colliderect(rect):
                self.jump_origin = None
                return
            if (min(previous_x, player.x) <= rect.centerx <= max(previous_x, player.x)
                    and hitbox.bottom <= rect.top):
                self.cleared_hazard = rect

    def _handle_hazards(self) -> None:
        if self.state != "playing" or self.player.invulnerable > 0:
            return
        world_time = self.intro_time + self.elapsed
        danger_rects = self.level.hazard_damage_rects(world_time)
        danger_rects.extend(self.trails.fire_rects())
        if any(rect.colliderect(self.player.hitbox) for rect in danger_rects):
            self._take_hazard_hit("ЛОВУШКА")

    def _take_hazard_hit(self, label: str) -> None:
        if self.state != "playing" or self.player.invulnerable > 0:
            return
        if "steel_skin" in self.effects:
            self._absorb_hit(None, "СТАЛЬНАЯ КОЖА ВЫДЕРЖАЛА")
            return
        self._damage(None, label)

    def _handle_hat_collisions(self) -> None:
        if self.state != "playing" or self.player.invulnerable > 0:
            return
        touching = [
            hat for hat in list(self.hats.hats)
            if hat.alive and hat.hitbox.colliderect(self.player.hitbox)
        ]
        if not touching:
            return

        if "hammer" in self.effects:
            for hat in touching:
                self._destroy_hat(hat, "hammer")
            return

        # Призрачная шляпа исчезает от касания и не ранит в этот момент.
        for hat in touching:
            if hat.shape == "ghost":
                self._destroy_hat(hat, "touch")
                return

        for hat in touching:
            if "steel_boots" in self.effects and self._is_stomp(hat):
                self._destroy_hat(hat, "stomp")
                self.player.vy = -390.0
                self.player.on_ground = False
                self.audio.play("stomp")
                return
            if "steel_skin" in self.effects:
                self._absorb_hit(hat, "СТАЛЬНАЯ КОЖА ВЫДЕРЖАЛА")
                return
            self._damage(hat)
            return

    def _is_stomp(self, hat: Hat) -> bool:
        return (
            self.player.vy > 40.0
            and self.previous_player_bottom <= hat.hitbox.top + 10
            and self.player.rect.bottom <= hat.hitbox.centery + 12
        )

    def _hammer_attack(self) -> None:
        hitbox = pygame.Rect(
            round(self.player.x - 58),
            round(self.player.y - 85),
            116,
            85,
        )
        for hat in list(self.hats.hats):
            if hat.alive and hat.hitbox.colliderect(hitbox):
                self._destroy_hat(hat, "hammer")

    def _destroy_hat(self, hat: Hat, reason: str) -> None:
        if not hat.alive:
            return
        self.hats.remove(hat)
        self.hats_destroyed += 1
        points = hat.definition.points(self.rng)
        self.score_points += points
        positive = points >= 0
        label = f"+{points}" if positive else str(points)
        self._add_text(
            hat.x,
            hat.y - 34,
            label,
            (255, 220, 124) if positive else (255, 126, 120),
        )
        colors = [
            hat.definition.body,
            hat.definition.highlight,
            hat.definition.band,
            (250, 236, 203),
        ]
        if hat.definition.effect == "death":
            colors = [(8, 8, 12), (52, 50, 61), (122, 110, 119), (190, 180, 170)]
        elif hat.definition.effect == "glitch":
            colors = [(52, 255, 196), (255, 74, 213), (255, 235, 94), (102, 255, 255)]
        elif hat.definition.effect == "fire":
            colors = [(255, 213, 111), (255, 123, 47), (173, 47, 27), (255, 246, 213)]
        elif hat.definition.effect == "slime":
            colors = [(50, 79, 47), (94, 143, 76), (158, 195, 113), (41, 58, 44)]
        elif hat.definition.effect == "electric":
            colors = [(140, 207, 255), (255, 239, 120), (68, 100, 190), (240, 252, 255)]
        self._add_particles(
            hat.x,
            hat.y - 14,
            count=18,
            colors=tuple(colors),
            speed=185,
            gravity=360,
            size=4.0,
        )
        if hat.definition.effect == "electric" and hat.definition.stun > 0:
            self.player.stun(hat.definition.stun)
            self.audio.play("zap")
            self._add_text(
                self.player.x,
                self.player.y - 58,
                f"ЭЛЕКТРОШОК · {hat.definition.stun:g} с",
                (132, 213, 255),
            )
            self._add_particles(
                self.player.x,
                self.player.y - 22,
                count=22,
                colors=((129, 215, 255), (255, 241, 147), (239, 254, 255)),
                speed=210,
                gravity=120,
                size=3.2,
            )
        self.audio.play("hit" if reason in {"hammer", "touch"} else "stomp")

    def _absorb_hit(self, hat: Hat | None, label: str) -> None:
        self.jump_origin = None
        self.effects.pop("steel_skin", None)
        if hat is not None:
            self.hats.remove(hat)
        self.player.invulnerable = max(self.player.invulnerable, 1.4)
        self.hit_flash = 0.18
        self.audio.play("armor_break")
        self._add_text(
            self.player.x,
            self.player.y - 48,
            label,
            (197, 218, 232),
        )
        self._add_particles(
            self.player.x,
            self.player.y - 24,
            count=20,
            colors=((181, 198, 214), (108, 123, 137), (243, 248, 255)),
            speed=190,
            gravity=260,
            size=4.0,
        )

    def _damage(self, hat: Hat | None = None, label: str = "УРОН") -> None:
        if self.state != "playing" or self.player.invulnerable > 0:
            return
        if hat is not None:
            self.hats.remove(hat)
        self.jump_origin = None
        self.lives -= 1
        self.damage_taken += 1
        self.score_points -= self.config.damage_penalty
        self.hit_flash = 0.4
        if self.lives > 0:
            self.audio.play("hit")
        self._add_stars(self.player.x, self.player.y - 22)
        penalty = (
            f"-{self.config.damage_penalty}"
            if self.config.damage_penalty > 0
            else ""
        )
        if self.lives <= 0:
            self.state = "game_over"
            if penalty:
                self._add_text(
                    self.player.x,
                    self.player.y - 58,
                    f"{label} {penalty}",
                    (255, 116, 109),
                )
            self.kong.set_laughing()
            self.audio.stop_music()
            self.audio.play("game_over")
            return

        self._clear_effects()
        checkpoint = self.level.checkpoints[self.level.active_checkpoint_index]
        self.player.reset(checkpoint.x, checkpoint.y, invulnerable=2.4)
        self.previous_player_bottom = self.player.y
        self.camera_y = self._desired_camera(snap=True)
        # Убираем шляпы рядом с точкой возрождения.
        for item in list(self.hats.hats):
            if abs(item.x - checkpoint.x) < 230 and abs(item.y - checkpoint.y) < 240:
                self.hats.remove(item)
        self._add_text(checkpoint.x, checkpoint.y - 52, "ЧЕКПОИНТ", (139, 228, 164))
        if penalty:
            self._add_text(
                checkpoint.x,
                checkpoint.y - 74,
                f"{label} {penalty}",
                (255, 126, 120),
            )
        self._add_particles(
            checkpoint.x,
            checkpoint.y,
            count=12,
            colors=((120, 214, 154), (238, 223, 159)),
            speed=100,
            gravity=80,
            size=3.0,
        )

    def _activate_checkpoint(self) -> None:
        if not self.player.on_ground:
            return
        index = self.level.beam_index_at(self.player.x, self.player.y)
        if index is None:
            return
        checkpoint = self.level.checkpoint_for_beam(index)
        if checkpoint is None:
            return
        if index < self.level.active_checkpoint_index:
            self.level.active_checkpoint_index = index
            self.audio.play("checkpoint")
            self._add_text(
                self.player.x,
                self.player.y - 52,
                f"ЧЕКПОИНТ · {int(self.level.altitude(checkpoint.y))} м",
                (143, 235, 166),
            )
            self._add_particles(
                checkpoint.x,
                checkpoint.y - 20,
                count=18,
                colors=((126, 222, 159), (243, 229, 163), (185, 245, 202)),
                speed=130,
                gravity=80,
                size=3.2,
            )

    def _collect_powerups(self) -> None:
        for definition in self.powerups.collect(self.player.hitbox):
            self.apply_powerup(definition)

    def _score_jump_overs(self) -> None:
        if not self.player.jumping or self.player.climbing:
            return
        player_rect = self.player.rect
        for hat in self.hats.hats:
            if not hat.alive or hat.hat_id in self.jumped_hats:
                continue
            hitbox = hat.hitbox
            horizontal = (
                player_rect.centerx > hitbox.left - 8
                and player_rect.centerx < hitbox.right + 8
            )
            above = (
                player_rect.bottom <= hitbox.top + 3
                and hitbox.top - player_rect.bottom <= 145
            )
            if horizontal and above:
                self.jumped_hats.add(hat.hat_id)
                if hat.shape == "ghost":
                    self._add_text(
                        hat.x,
                        hat.y - 40,
                        "ПРИЗРАК!",
                        (200, 234, 238),
                    )
                    self._take_hazard_hit("ПРИЗРАК")
                    return
                self.hats_jumped += 1
                points = self.config.jump_over_hat_score
                self.score_points += points
                self._add_text(hat.x, hat.y - 38, f"ПРЫЖОК +{points}", (255, 209, 107))
                self.audio.play("select")

    def _score_under_hats(self) -> None:
        if self.player.jumping or self.player.climbing:
            return
        player_rect = self.player.rect
        for hat in self.hats.hats:
            if not hat.alive or hat.shape != "jumping" or not hat.is_airborne_hop:
                continue
            key = (hat.hat_id, hat.hop_count)
            if key in self.under_jumped:
                continue
            hitbox = hat.hitbox
            horizontal = (
                player_rect.centerx > hitbox.left - 10
                and player_rect.centerx < hitbox.right + 10
            )
            under = (
                player_rect.top >= hitbox.bottom - 2
                and player_rect.top - hitbox.bottom <= 90
            )
            if horizontal and under:
                self.under_jumped.add(key)
                points = self.config.under_jumping_hat_score
                self.score_points += points
                self._add_text(
                    hat.x,
                    player_rect.top - 18,
                    f"ПОД ШЛЯПОЙ +{points}",
                    (158, 231, 195),
                )
                self.audio.play("select")

    def _update_camera(self, dt: float, snap: bool = False) -> None:
        desired = self._desired_camera(snap)
        if snap:
            self.camera_y = desired
            return
        smoothing = 1.0 - math.exp(-self.config.camera.follow_smoothing * dt)
        self.camera_y += (desired - self.camera_y) * smoothing
        self.camera_y = max(0.0, min(self.level.max_camera, self.camera_y))

    def _desired_camera(self, snap: bool = False) -> float:
        feet_screen = self.player.y - self.camera_y
        desired = self.camera_y
        if feet_screen > 505:
            desired = self.player.y - 505
        elif feet_screen < 280:
            desired = self.player.y - 280
        if snap:
            # При возрождении ставим камеру так, чтобы чекпоинт был по центру.
            desired = self.level.camera_for_player(self.player.y)
        return max(0.0, min(self.level.max_camera, desired))

    # ---------------------------------------------------------------- victory
    def _win(self) -> None:
        self.state = "won"
        self.score_points += self.config.victory_score
        self.goal_flash = 0.7
        self.kong.set_angry()
        self.audio.play("win")
        self._add_text(self.level.goal_x, self.level.goal_y - 70, f"+{self.config.victory_score}", (255, 224, 139))
        for _ in range(60):
            self._add_confetti(self.level.goal_x, self.level.goal_y - 40)

    # -------------------------------------------------------------- particles
    def _add_particles(
        self,
        x: float,
        y: float,
        count: int,
        colors: tuple[tuple[int, int, int], ...],
        speed: float,
        gravity: float,
        size: float = 3.0,
    ) -> None:
        for _ in range(count):
            angle = self.rng.uniform(0, math.tau)
            velocity = self.rng.uniform(speed * 0.35, speed)
            life = self.rng.uniform(0.25, 0.7)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    vx=math.cos(angle) * velocity,
                    vy=math.sin(angle) * velocity - speed * 0.25,
                    life=life,
                    max_life=life,
                    color=self.rng.choice(colors),
                    size=self.rng.uniform(1.5, size),
                    gravity=gravity,
                )
            )

    def _add_dust(self, x: float, y: float, count: int) -> None:
        self._add_particles(
            x,
            y - 2,
            count,
            colors=((210, 178, 128), (175, 146, 112), (238, 212, 164)),
            speed=55,
            gravity=180,
            size=2.5,
        )

    def _add_stars(self, x: float, y: float) -> None:
        self._add_particles(
            x,
            y,
            count=14,
            colors=((255, 235, 139), (255, 178, 84), (249, 95, 80), (255, 255, 255)),
            speed=180,
            gravity=220,
            size=4.0,
        )

    def _add_confetti(self, x: float, y: float) -> None:
        self._add_particles(
            x,
            y,
            count=1,
            colors=((255, 217, 112), (232, 83, 85), (115, 189, 203), (250, 244, 221)),
            speed=250,
            gravity=150,
            size=4.5,
        )

    def _add_text(
        self,
        x: float,
        y: float,
        text: str,
        color: tuple[int, int, int],
    ) -> None:
        self.texts.append(FloatingText(x=x, y=y, text=text, color=color))

    def _update_particles(self, dt: float) -> None:
        for particle in self.particles:
            particle.update(dt)
        self.particles = [item for item in self.particles if item.life > 0]

    def _update_texts(self, dt: float) -> None:
        for text in self.texts:
            text.update(dt)
        self.texts = [item for item in self.texts if item.life > 0]
