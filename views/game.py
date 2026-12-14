from __future__ import annotations

import math
import pygame
from settings import HEIGHT, WIDTH
from assets import font
from views.powerups import draw_hammer_player, draw_steel_boots, draw_steel_skin


class ParticleView:
    def draw(self, surface: pygame.Surface, camera_y: float) -> None:
        if self.life <= 0:
            return
        ratio = max(0.0, self.life / self.max_life)
        alpha = int(255 * ratio)
        radius = max(1, round(self.size * (0.5 + ratio * 0.5)))
        spark = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(
            spark,
            (*self.color, alpha),
            (radius + 1, radius + 1),
            radius,
        )
        surface.blit(
            spark,
            (round(self.x - radius - 1), round(self.y - camera_y - radius - 1)),
        )


class FloatingTextView:
    def draw(self, surface: pygame.Surface, camera_y: float) -> None:
        if self.life <= 0:
            return
        alpha = int(255 * min(1.0, self.life / self.max_life * 1.6))
        label = font(15, True).render(self.text, True, self.color)
        label.set_alpha(alpha)
        shadow = font(15, True).render(self.text, True, (17, 12, 12))
        shadow.set_alpha(int(alpha * 0.75))
        x = round(self.x - label.get_width() / 2)
        y = round(self.y - camera_y)
        surface.blit(shadow, (x + 2, y + 2))
        surface.blit(label, (x, y))


class GameView:
    def draw(self, surface: pygame.Surface) -> None:
        world_time = self.intro_time + self.elapsed
        self.level.draw(
            surface,
            world_time,
            self.camera_y,
            self.level.active_checkpoint_index,
        )
        self.trails.draw(surface, self.camera_y, world_time)
        self.powerups.draw(surface, self.camera_y, world_time)
        self.kong.draw(surface, self.camera_y)
        self.hats.draw(surface, self.camera_y)
        self.player.draw(surface, self.camera_y)
        if self.player.stun_timer > 0:
            self.draw_stun(surface, self.player, self.camera_y, world_time)

        # Эффекты способностей поверх игрока.
        if "steel_boots" in self.effects:
            draw_steel_boots(surface, self.player.rect, self.camera_y, self.player.time)
        if "steel_skin" in self.effects:
            draw_steel_skin(surface, self.player.rect, self.camera_y, self.player.time)
        if "hammer" in self.effects:
            progress = (
                1.0 - self.hammer_swing / 0.22 if self.hammer_swing > 0 else 0.0
            )
            draw_hammer_player(
                surface,
                self.player.x,
                self.player.y - self.camera_y,
                self.player.facing,
                progress,
                world_time,
            )

        for particle in self.particles:
            particle.draw(surface, self.camera_y)
        for text in self.texts:
            text.draw(surface, self.camera_y)

        if self.hit_flash > 0:
            alpha = int(130 * min(1.0, self.hit_flash / 0.4))
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((202, 46, 47, alpha))
            surface.blit(flash, (0, 0))
        if self.goal_flash > 0:
            alpha = int(150 * min(1.0, self.goal_flash / 0.7))
            glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            glow.fill((255, 221, 121, alpha))
            surface.blit(glow, (0, 0))

        if self.state == "intro":
            self._draw_intro(surface)

    def _draw_intro(self, surface: pygame.Surface) -> None:
        camera = self.config.camera
        if self.intro_time < camera.intro_hold:
            alpha = 255
            text = "ХА-ХА-ХА!"
            sub = "Don Kong смеётся над тобой"
        else:
            progress = min(
                1.0,
                (self.intro_time - camera.intro_hold) / max(0.1, camera.intro_descent),
            )
            alpha = int(255 * min(1.0, (1.0 - progress) * 2.0 + 0.25))
            text = "100 МЕТРОВ ВВЕРХ"
            sub = (
                f"Одна башня · {self.level.platform_count} платформ · "
                f"{self.level.hazard_count} ловушек · спаси кошку Вито Корлеоне!"
            )
        label = font(31, True).render(text, True, (247, 205, 112))
        label.set_alpha(alpha)
        sublabel = font(14, True).render(sub, True, (233, 224, 203))
        sublabel.set_alpha(int(alpha * 0.9))
        x = (WIDTH - label.get_width()) // 2
        y = HEIGHT - 98
        panel = pygame.Surface((max(label.get_width(), sublabel.get_width()) + 52, 68), pygame.SRCALPHA)
        panel.fill((5, 10, 16, int(alpha * 0.72)))
        surface.blit(panel, ((WIDTH - panel.get_width()) // 2, y - 13))
        surface.blit(label, (x, y))
        surface.blit(sublabel, ((WIDTH - sublabel.get_width()) // 2, y + 38))

    @staticmethod
    def draw_stun(surface: pygame.Surface, player, camera_y: float, time: float) -> None:
        x = round(player.x)
        y = round(player.y - camera_y - 20)
        for ring in range(2):
            points: list[tuple[int, int]] = []
            for index in range(9):
                angle = time * (7 + ring * 2) + index * math.tau / 9
                radius = 18 + ring * 8 + math.sin(time * 15 + index) * 4
                points.append(
                    (
                        round(x + math.cos(angle) * radius),
                        round(y + math.sin(angle) * radius * 0.75),
                    )
                )
            pygame.draw.lines(surface, (124, 218, 255), True, points, 2)
        for index in range(4):
            angle = time * 9 + index * 1.7
            pygame.draw.circle(
                surface,
                (233, 252, 255),
                (
                    round(x + math.cos(angle) * (24 + index * 3)),
                    round(y + math.sin(angle) * (17 + index * 2)),
                ),
                1 + index % 2,
            )
