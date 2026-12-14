from __future__ import annotations

import math
import pygame
from assets import custom_sprite, pixel_sprite


class PlayerView:
    def draw(self, surface: pygame.Surface, camera_y: float = 0) -> None:
        if self.invulnerable > 0 and int(self.time * 18) % 2 == 0:
            return

        x = round(self.x)
        y = round(self.y - camera_y)
        facing = self.facing
        shadow = pygame.Surface((30, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 85), shadow.get_rect())
        surface.blit(shadow, (x - 15, y - 3))

        pose, frame = self._animation_frame()
        sprite = custom_sprite(f"player/{pose}.png", (32, 42)) or custom_sprite("player.png", (32, 42))
        if sprite is None:
            sprite = pixel_sprite(f"Carleone/Carleone{frame}.png", 40, facing < 0 and not self.climbing)
        elif facing < 0:
            sprite = pygame.transform.flip(sprite, True, False)
        surface.blit(sprite, sprite.get_rect(midbottom=(x, y)))

        if self.invulnerable > 0:
            shield = pygame.Surface((46, 52), pygame.SRCALPHA)
            alpha = 65 + int(35 * (0.5 + 0.5 * math.sin(self.time * 8)))
            pygame.draw.ellipse(shield, (255, 215, 120, alpha), shield.get_rect(), width=2)
            surface.blit(shield, (x - 23, y - 44))

    def _animation_frame(self) -> tuple[str, int]:
        if self.climbing:
            # При спуске те же кадры выхода проигрываются в обратном порядке.
            if self.ladder is not None:
                distance = self.y - self.ladder.top
                if 0 <= distance < 30:
                    return "climb", (12, 11, 10, 9, 8)[int(distance / 6)]
            return "climb", (6, 7)[int(self.climb_phase * 2 / math.pi) % 2]
        if not self.on_ground:
            return "jump", 5 if self.vy < 0 else 4
        if self.walk_phase:
            return "walk", (2, 3, 4, 3)[int(self.walk_phase * 2 / math.pi) % 4]
        return "idle", 1
