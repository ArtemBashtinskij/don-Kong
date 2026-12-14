from __future__ import annotations

import math
import pygame
FIRE_COLOR = (255, 126, 42)
FIRE_LIGHT = (255, 224, 113)
SLIME_COLOR = (40, 69, 43)
SLIME_LIGHT = (86, 138, 72)


class SpikesView:
    def draw(self, surface: pygame.Surface, camera_y: float, time: float) -> None:
        y = round(self.y - camera_y)
        if not (-30 <= y <= 640):
            return
        rect = self.rect.move(0, -round(camera_y))
        pygame.draw.rect(surface, (57, 41, 39), (rect.x, y - 4, rect.width, 5))
        count = max(2, int(self.width // 13))
        spacing = self.width / count
        for index in range(count):
            left = round(self.x - self.width / 2 + index * spacing)
            points = [
                (left, y),
                (left + round(spacing / 2), y - 13),
                (left + round(spacing), y),
            ]
            pygame.draw.polygon(surface, (34, 30, 35), points)
            pygame.draw.polygon(
                surface,
                (196, 189, 190),
                [
                    (left + 2, y - 1),
                    (left + round(spacing / 2), y - 11),
                    (left + round(spacing) - 2, y - 1),
                ],
            )
            pygame.draw.line(
                surface,
                (247, 244, 238),
                (left + round(spacing / 2), y - 10),
                (left + round(spacing / 2) + 2, y - 3),
                1,
            )


class SlowPuddleView:
    def draw(self, surface: pygame.Surface, camera_y: float, time: float) -> None:
        y = round(self.y - camera_y)
        if not (-20 <= y <= 620):
            return
        width = round(self.width)
        layer = pygame.Surface((width + 12, 22), pygame.SRCALPHA)
        pygame.draw.ellipse(layer, (*SLIME_COLOR, 190), (6, 5, width, 14))
        pygame.draw.ellipse(layer, (70, 108, 64, 210), (14, 7, width - 16, 7))
        for index in range(3):
            bubble = (
                int(self.width * (0.24 + index * 0.22))
                + int(math.sin(time * 2.1 + self.phase + index) * 3)
            )
            pygame.draw.circle(
                layer, (128, 175, 99, 175),
                (bubble, 8 + index % 2 * 4), 2 + index % 2,
            )
        surface.blit(layer, (round(self.x - self.width / 2 - 6), y - 13))


class ChainBallView:
    def draw(self, surface: pygame.Surface, camera_y: float, time: float) -> None:
        x, y = self.center(time)
        screen_x = round(x)
        screen_y = round(y - camera_y)
        pivot_y = round(self.pivot_y - camera_y)
        if screen_y < -60 or screen_y > 680:
            return
        pivot = (round(self.pivot_x), pivot_y)
        distance = max(1.0, math.hypot(x - self.pivot_x, y - self.pivot_y))
        pygame.draw.line(
            surface, (76, 70, 72), pivot, (screen_x, screen_y), 2
        )
        for step in range(7, int(distance) - 7, 8):
            ratio = step / distance
            link_x = round(self.pivot_x + (x - self.pivot_x) * ratio)
            link_y = round(self.pivot_y + (y - self.pivot_y) * ratio)
            pygame.draw.circle(surface, (45, 41, 46), (link_x, link_y), 4)
            pygame.draw.circle(surface, (133, 125, 127), (link_x, link_y), 3, 1)
        pygame.draw.circle(surface, (38, 35, 41), pivot, 6)
        pygame.draw.circle(surface, (147, 135, 127), pivot, 4, 1)

        pygame.draw.circle(surface, (28, 27, 33), (screen_x + 3, screen_y + 4), self.radius + 2)
        pygame.draw.circle(surface, (76, 74, 84), (screen_x, screen_y), self.radius)
        pygame.draw.circle(surface, (120, 117, 125), (screen_x, screen_y), self.radius, 2)
        pygame.draw.circle(
            surface, (173, 167, 166),
            (screen_x - 6, screen_y - 6), 5,
        )
        pygame.draw.circle(
            surface, (229, 222, 206),
            (screen_x - 7, screen_y - 7), 2,
        )
        for index in range(8):
            angle = time * self.speed * 0.2 + index * math.tau / 8
            base_x = screen_x + math.cos(angle) * (self.radius - 2)
            base_y = screen_y + math.sin(angle) * (self.radius - 2)
            tip_x = screen_x + math.cos(angle) * (self.radius + 8)
            tip_y = screen_y + math.sin(angle) * (self.radius + 8)
            side = angle + 1.25
            side_x = screen_x + math.cos(side) * (self.radius + 2)
            side_y = screen_y + math.sin(side) * (self.radius + 2)
            pygame.draw.polygon(
                surface, (51, 50, 59),
                [(base_x, base_y), (tip_x, tip_y), (side_x, side_y)],
            )
            pygame.draw.line(
                surface, (192, 189, 196),
                (base_x, base_y), (tip_x, tip_y), 1,
            )


class FlameVentView:
    def draw(self, surface: pygame.Surface, camera_y: float, time: float) -> None:
        y = round(self.y - camera_y)
        if not (-60 <= y <= 640):
            return
        pygame.draw.rect(surface, (39, 34, 40), (round(self.x - 17), y - 5, 34, 8))
        pygame.draw.rect(surface, (123, 109, 100), (round(self.x - 14), y - 7, 28, 4))
        for offset in (-9, -3, 3, 9):
            pygame.draw.line(
                surface, (27, 25, 30),
                (round(self.x + offset), y - 6), (round(self.x + offset), y - 1), 2,
            )
        if not self.is_active(time):
            glow = 0.5 + 0.5 * math.sin(time * 2.0 + self.phase)
            pygame.draw.circle(
                surface, (146, 70, 42),
                (round(self.x), y - 6), 2 + int(glow > 0.6),
            )
            return

        progress = ((time + self.phase) % self.period) / self.active_time
        height = 34 + int(math.sin(progress * math.pi) * 18)
        glow = pygame.Surface((58, 72), pygame.SRCALPHA)
        for radius in range(28, 8, -4):
            pygame.draw.circle(
                glow, (255, 102, 40, max(0, 4 + radius // 4)),
                (29, 44), radius,
            )
        surface.blit(glow, (round(self.x - 29), y - 67))
        flicker = math.sin(time * 23 + self.phase) * 4
        pygame.draw.polygon(
            surface, FIRE_COLOR,
            [
                (round(self.x - 12), y - 6),
                (round(self.x - 7 + flicker), y - height + 9),
                (round(self.x), y - height - 5),
                (round(self.x + 8 - flicker), y - height + 10),
                (round(self.x + 12), y - 6),
            ],
        )
        pygame.draw.polygon(
            surface, FIRE_LIGHT,
            [
                (round(self.x - 6), y - 7),
                (round(self.x - 2), y - height * 0.68),
                (round(self.x + 3), y - height + 14),
                (round(self.x + 7), y - 7),
            ],
        )


class FireTrailView:
    def draw(self, surface: pygame.Surface, camera_y: float, time: float) -> None:
        if not self.alive:
            return
        y = round(self.y - camera_y)
        if not (-40 <= y <= 640):
            return
        fade = max(0.0, 1.0 - self.age / self.lifetime)
        height = 10 + int(fade * 8) + int(math.sin(time * 18 + self.phase) * 3)
        width = 8 + int(fade * 5)
        pygame.draw.ellipse(
            surface, (74, 38, 29),
            (round(self.x - 10), y - 6, 20, 6),
        )
        pygame.draw.polygon(
            surface, (222, 78, 38),
            [
                (round(self.x - width), y - 2),
                (round(self.x - width * 0.5), y - height),
                (round(self.x), y - height - 5),
                (round(self.x + width * 0.6), y - height + 1),
                (round(self.x + width), y - 2),
            ],
        )
        pygame.draw.polygon(
            surface, FIRE_LIGHT,
            [
                (round(self.x - 3), y - 2),
                (round(self.x), y - height + 2),
                (round(self.x + 4), y - 2),
            ],
        )


class SlimeTrailView:
    def draw(self, surface: pygame.Surface, camera_y: float, time: float) -> None:
        if not self.alive:
            return
        y = round(self.y - camera_y)
        if not (-20 <= y <= 620):
            return
        fade = max(0.0, 1.0 - self.age / self.lifetime)
        width = 22 + int(fade * 14)
        layer = pygame.Surface((width + 8, 18), pygame.SRCALPHA)
        pygame.draw.ellipse(
            layer, (*SLIME_COLOR, int(80 + 120 * fade)),
            (3, 5, width, 11),
        )
        pygame.draw.ellipse(
            layer, (*SLIME_LIGHT, int(70 + 100 * fade)),
            (7, 7, width - 8, 4),
        )
        bubble = 5 + int(math.sin(time * 3.1 + self.phase) * 2)
        pygame.draw.circle(layer, (123, 167, 97, int(150 * fade)), (bubble + 5, 8), 2)
        surface.blit(layer, (round(self.x - width / 2 - 4), y - 12))


class TrailManagerView:
    def draw(self, surface: pygame.Surface, camera_y: float, time: float) -> None:
        for slime in self.slimes:
            slime.draw(surface, camera_y, time)
        for fire in self.fires:
            fire.draw(surface, camera_y, time)
