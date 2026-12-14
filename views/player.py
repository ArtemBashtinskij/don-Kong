from __future__ import annotations

import math
import pygame
from assets import custom_sprite


class PlayerView:
    def draw(self, surface: pygame.Surface, camera_y: float = 0) -> None:
        if self.invulnerable > 0 and int(self.time * 18) % 2 == 0:
            return

        x = round(self.x)
        y = round(self.y - camera_y)
        facing = self.facing
        walking = self.on_ground and not self.climbing and abs(self.vy) < 20
        swing = math.sin(self.walk_phase) * 3.2 if walking else 0.0
        if self.climbing:
            swing = math.sin(self.climb_phase) * 3.2

        shadow = pygame.Surface((30, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 85), shadow.get_rect())
        surface.blit(shadow, (x - 15, y - 3))

        pose = "climb" if self.climbing else "jump" if not self.on_ground else (
            "walk" if self.walk_phase else "idle")
        sprite = custom_sprite(f"player/{pose}.png", (32, 42)) or custom_sprite("player.png", (32, 42))
        if sprite is not None:
            if facing < 0:
                sprite = pygame.transform.flip(sprite, True, False)
            surface.blit(sprite, sprite.get_rect(midbottom=(x, y)))
            return

        # Ноги и ботинки.
        if self.climbing:
            leg_shift = int(math.sin(self.climb_phase) * 3)
            self._draw_limb(surface, x - 5, y - 15, x - 9, y - 4, 4, self.OVERALLS_DARK)
            self._draw_limb(surface, x + 5, y - 15, x + 9, y - 4, 4, self.OVERALLS_DARK)
            pygame.draw.ellipse(surface, self.BOOT, (x - 13 + leg_shift, y - 6, 10, 5))
            pygame.draw.ellipse(surface, self.BOOT, (x + 3 - leg_shift, y - 6, 10, 5))
        elif not self.on_ground:
            tuck = 3 if self.vy < 0 else 0
            pygame.draw.rect(surface, self.BOOT, (x - 9, y - 7 - tuck, 8, 5), border_radius=2)
            pygame.draw.rect(surface, self.BOOT, (x + 2, y - 5 - tuck, 8, 5), border_radius=2)
            pygame.draw.rect(surface, self.OVERALLS_DARK, (x - 7, y - 16, 6, 10), border_radius=2)
            pygame.draw.rect(surface, self.OVERALLS_DARK, (x + 2, y - 15, 6, 10), border_radius=2)
        else:
            left_foot = x - 8 + int(swing)
            right_foot = x + 1 - int(swing)
            pygame.draw.rect(surface, self.OVERALLS_DARK, (x - 7, y - 17, 6, 12), border_radius=2)
            pygame.draw.rect(surface, self.OVERALLS_DARK, (x + 1, y - 17, 6, 12), border_radius=2)
            pygame.draw.ellipse(surface, self.BOOT, (left_foot - 1, y - 6, 9, 5))
            pygame.draw.ellipse(surface, self.BOOT, (right_foot - 1, y - 6, 9, 5))

        # Корпус.
        pygame.draw.rect(surface, self.OVERALLS, (x - 9, y - 27, 18, 14), border_radius=3)
        pygame.draw.rect(surface, self.OVERALLS_DARK, (x - 9, y - 16, 18, 3), border_radius=1)
        pygame.draw.rect(surface, self.SHIRT, (x - 10, y - 27, 3, 9), border_radius=1)
        pygame.draw.rect(surface, self.SHIRT, (x + 7, y - 27, 3, 9), border_radius=1)
        pygame.draw.line(surface, self.OVERALLS_DARK, (x - 6, y - 26), (x - 4, y - 19), 2)
        pygame.draw.line(surface, self.OVERALLS_DARK, (x + 6, y - 26), (x + 4, y - 19), 2)
        pygame.draw.circle(surface, (237, 190, 73), (x - 5, y - 20), 1)
        pygame.draw.circle(surface, (237, 190, 73), (x + 5, y - 20), 1)

        # Руки.
        if self.climbing:
            arm_shift = int(math.sin(self.climb_phase) * 3)
            self._draw_limb(surface, x - 8, y - 25, x - 11, y - 37 + arm_shift, 3, self.SHIRT)
            self._draw_limb(surface, x + 8, y - 25, x + 11, y - 37 - arm_shift, 3, self.SHIRT)
            pygame.draw.circle(surface, self.SKIN, (x - 11, y - 36 + arm_shift), 2)
            pygame.draw.circle(surface, self.SKIN, (x + 11, y - 36 - arm_shift), 2)
        elif not self.on_ground:
            self._draw_limb(surface, x - 8, y - 26, x - 14, y - 30, 4, self.SHIRT)
            self._draw_limb(surface, x + 8, y - 26, x + 14, y - 30, 4, self.SHIRT)
            pygame.draw.circle(surface, self.SKIN, (x - 15, y - 30), 2)
            pygame.draw.circle(surface, self.SKIN, (x + 15, y - 30), 2)
        else:
            arm_swing = int(-swing * 0.6)
            self._draw_limb(surface, x - 9, y - 25, x - 11, y - 16 + arm_swing, 3, self.SHIRT)
            self._draw_limb(surface, x + 9, y - 25, x + 11, y - 16 - arm_swing, 3, self.SHIRT)
            pygame.draw.circle(surface, self.SKIN, (x - 11, y - 15 + arm_swing), 2)
            pygame.draw.circle(surface, self.SKIN, (x + 11, y - 15 - arm_swing), 2)

        # Голова.
        pygame.draw.circle(surface, self.OUTLINE, (x, y - 32), 9)
        pygame.draw.circle(surface, self.SKIN, (x, y - 32), 8)
        pygame.draw.circle(surface, self.SKIN_DARK, (x - facing * 7, y - 30), 2)
        pygame.draw.rect(surface, self.HAIR, (x - 8, y - 36, 16, 3), border_radius=1)
        pygame.draw.rect(surface, self.OUTLINE, (x + facing * 2 - 1, y - 33, 2, 2))
        pygame.draw.rect(surface, self.OUTLINE, (x + facing * 5 - 1, y - 33, 2, 2))
        pygame.draw.rect(surface, self.HAIR, (x - 5 + facing * 2, y - 28, 10, 2), border_radius=1)
        pygame.draw.rect(surface, self.HAIR, (x - 7 + facing * 3, y - 27, 4, 1), border_radius=1)

        # Кепка.
        cap_y = y - 40
        pygame.draw.arc(surface, self.OUTLINE, (x - 9, cap_y - 1, 18, 12), 3.14, 6.28, 4)
        pygame.draw.arc(surface, self.CAP, (x - 8, cap_y, 16, 11), 3.14, 6.28, 6)
        pygame.draw.rect(surface, self.CAP, (x - 8, y - 38, 16, 3), border_radius=1)
        brim_start = x + 3 if facing > 0 else x - 14
        pygame.draw.rect(surface, self.CAP_DARK, (brim_start, y - 37, 11, 3), border_radius=1)
        pygame.draw.circle(surface, (245, 223, 129), (x + facing * 2, y - 40), 1)

        if self.invulnerable > 0:
            shield = pygame.Surface((46, 52), pygame.SRCALPHA)
            alpha = 65 + int(35 * (0.5 + 0.5 * math.sin(self.time * 8)))
            pygame.draw.ellipse(shield, (255, 215, 120, alpha), shield.get_rect(), width=2)
            surface.blit(shield, (x - 23, y - 44))

    @staticmethod
    def _draw_limb(
        surface: pygame.Surface,
        start_x: float,
        start_y: float,
        end_x: float,
        end_y: float,
        width: int,
        color: tuple[int, int, int],
    ) -> None:
        pygame.draw.line(surface, (35, 31, 34), (start_x, start_y), (end_x, end_y), width + 1)
        pygame.draw.line(surface, color, (start_x, start_y), (end_x, end_y), width)