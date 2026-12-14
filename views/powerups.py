from __future__ import annotations
from game_config import PowerupDefinition

import math
import pygame
from settings import HEIGHT

def draw_powerup_icon(
    surface: pygame.Surface,
    definition: PowerupDefinition,
    center: tuple[int, int],
    size: int = 30,
    time: float = 0.0,
) -> None:
    """Рисует узнаваемую иконку способности без внешних ассетов."""
    x, y = center
    scale = size / 30.0
    color = definition.color

    if definition.key == "hammer":
        handle_end = (x + 9 * scale, y - 11 * scale)
        pygame.draw.line(
            surface, (102, 62, 35),
            (x - 8 * scale, y + 11 * scale), handle_end,
            max(2, int(4 * scale)),
        )
        head = pygame.Rect(
            int(x + 2 * scale), int(y - 16 * scale),
            int(18 * scale), int(9 * scale),
        )
        pygame.draw.rect(surface, (67, 66, 72), head, border_radius=2)
        pygame.draw.rect(surface, color, head.inflate(-2, -2), border_radius=2)
        pygame.draw.line(
            surface, (255, 238, 185),
            (head.x + 2, head.y + 2), (head.right - 3, head.y + 2), 1,
        )
    elif definition.key == "steel_boots":
        boot = [
            (x - 11 * scale, y - 8 * scale),
            (x + 1 * scale, y - 8 * scale),
            (x + 1 * scale, y + 4 * scale),
            (x + 13 * scale, y + 4 * scale),
            (x + 13 * scale, y + 11 * scale),
            (x - 11 * scale, y + 11 * scale),
        ]
        pygame.draw.polygon(surface, (47, 53, 61), boot)
        inner = [
            (x - 8 * scale, y - 5 * scale),
            (x - 1 * scale, y - 5 * scale),
            (x - 1 * scale, y + 6 * scale),
            (x + 10 * scale, y + 6 * scale),
            (x + 10 * scale, y + 8 * scale),
            (x - 8 * scale, y + 8 * scale),
        ]
        pygame.draw.polygon(surface, color, inner)
        pygame.draw.line(
            surface, (245, 250, 255),
            (x - 6 * scale, y - 3 * scale), (x + 6 * scale, y - 3 * scale), 1,
        )
        pygame.draw.circle(
            surface, (245, 250, 255),
            (x + 8 * scale, y + 7 * scale), max(1, int(scale)),
        )
    elif definition.key == "extra_life":
        heart = pygame.Surface((int(36 * scale), int(32 * scale)), pygame.SRCALPHA)
        cx, cy = heart.get_width() // 2, heart.get_height() // 2
        pygame.draw.circle(heart, color, (cx - 7 * scale, cy - 4 * scale), 8 * scale)
        pygame.draw.circle(heart, color, (cx + 7 * scale, cy - 4 * scale), 8 * scale)
        pygame.draw.polygon(heart, color, [
            (cx - 14 * scale, cy - 1 * scale),
            (cx + 14 * scale, cy - 1 * scale),
            (cx, cy + 14 * scale),
        ])
        pygame.draw.circle(
            heart, (255, 205, 210),
            (int(cx - 6 * scale), int(cy - 5 * scale)), max(1, int(2 * scale)),
        )
        surface.blit(heart, (x - cx, y - cy))
    elif definition.key in {"speed", "lightning"}:
        bolt = [
            (x - 2 * scale, y - 15 * scale),
            (x + 10 * scale, y - 15 * scale),
            (x + 2 * scale, y - 2 * scale),
            (x + 12 * scale, y - 2 * scale),
            (x - 7 * scale, y + 16 * scale),
            (x - 1 * scale, y + 3 * scale),
            (x - 10 * scale, y + 3 * scale),
        ]
        pygame.draw.polygon(surface, (35, 84, 78), bolt)
        pygame.draw.polygon(surface, color, [(px, py) for px, py in bolt])
        pygame.draw.lines(surface, (233, 255, 246), False, bolt[:4], 1)
    elif definition.key == "steel_skin":
        shield = [
            (x, y - 15 * scale),
            (x + 13 * scale, y - 9 * scale),
            (x + 10 * scale, y + 8 * scale),
            (x, y + 16 * scale),
            (x - 10 * scale, y + 8 * scale),
            (x - 13 * scale, y - 9 * scale),
        ]
        pygame.draw.polygon(surface, (48, 55, 64), shield)
        pygame.draw.polygon(surface, color, [(px, py) for px, py in shield])
        pygame.draw.lines(surface, (234, 244, 252), True, shield, max(1, int(scale)))
        for offset in (-5, 0, 5):
            pygame.draw.circle(
                surface, (89, 101, 113),
                (round(x + offset * scale), round(y + 2 * scale)),
                max(1, int(scale)),
            )
    else:
        pygame.draw.circle(surface, color, (x, y), int(11 * scale))
        pygame.draw.circle(surface, (255, 255, 255), (x, y), int(7 * scale), 2)

def draw_hammer_player(
    surface: pygame.Surface,
    x: float,
    baseline_y: float,
    facing: int,
    swing: float,
    time: float,
) -> None:
    """Молоток над игроком: быстро проносится по дуге."""
    hammer = pygame.Surface((54, 54), pygame.SRCALPHA)
    cy = 27
    cx = 27
    pygame.draw.line(hammer, (84, 49, 27), (cx - 5, cy + 18), (cx + 8, cy - 9), 4)
    head = pygame.Rect(cx + 1, cy - 19, 23, 11)
    pygame.draw.rect(hammer, (51, 52, 58), head, border_radius=2)
    pygame.draw.rect(hammer, (178, 188, 198), head.inflate(-2, -2), border_radius=2)
    pygame.draw.line(
        hammer, (248, 240, 205),
        (head.x + 2, head.y + 2), (head.right - 3, head.y + 2), 1,
    )
    if facing < 0:
        hammer = pygame.transform.flip(hammer, True, False)
    angle = facing * (-28 + math.sin(swing * math.pi) * 80)
    image = pygame.transform.rotozoom(hammer, angle, 1.0)
    center = (round(x + facing * 5), round(baseline_y - 31))
    surface.blit(image, image.get_rect(center=center))
    arc_rect = pygame.Rect(round(x - 27), round(baseline_y - 55), 54, 52)
    if 0 < swing < 1:
        pygame.draw.arc(surface, (255, 213, 120), arc_rect, 2.75, 5.95, 2)

def draw_steel_boots(
    surface: pygame.Surface,
    player_rect: pygame.Rect,
    camera_y: float,
    time: float,
) -> None:
    screen_bottom = player_rect.bottom - camera_y
    for offset in (-7, 6):
        rect = pygame.Rect(
            round(player_rect.centerx + offset - 6),
            round(screen_bottom - 7), 12, 7,
        )
        pygame.draw.rect(surface, (52, 59, 68), rect, border_radius=2)
        pygame.draw.rect(surface, (184, 201, 218), rect.inflate(-2, -2), border_radius=2)
        pygame.draw.line(
            surface, (245, 250, 255),
            (rect.left + 2, rect.top + 1), (rect.right - 3, rect.top + 1), 1,
        )
    sparkle = 0.5 + 0.5 * math.sin(time * 7)
    pygame.draw.circle(
        surface, (240, 250, 255),
        (round(player_rect.centerx + 9), round(screen_bottom - 12)),
        1 + int(sparkle > 0.75),
    )

def draw_steel_skin(
    surface: pygame.Surface,
    player_rect: pygame.Rect,
    camera_y: float,
    time: float,
) -> None:
    layer = pygame.Surface((46, 52), pygame.SRCALPHA)
    alpha = 70 + int(30 * (0.5 + 0.5 * math.sin(time * 6)))
    # Полупрозрачная кираса и блик поверх костюма.
    pygame.draw.polygon(layer, (148, 181, 210, 170),
                        [(13, 18), (33, 18), (31, 31), (23, 35), (15, 31)])
    pygame.draw.lines(layer, (235, 248, 255, 210), False,
                      [(14, 19), (23, 23), (32, 19)], 2)
    pygame.draw.ellipse(layer, (163, 181, 199, alpha), (2, 2, 42, 48), width=2)
    surface.blit(layer, (player_rect.centerx - 23, player_rect.bottom - camera_y - 45))


class PowerupView:
    def draw(self, surface: pygame.Surface, camera_y: float, time: float) -> None:
        screen_y = self.y - camera_y
        if screen_y < -60 or screen_y > HEIGHT + 60:
            return
        if self.lifetime - self.age < 3.0 and int(self.age * 10) % 2 == 0:
            return
        bob = math.sin(time * 2.8 + self.phase) * 3.0
        center = (round(self.x), round(screen_y - 23 + bob))

        glow = pygame.Surface((66, 66), pygame.SRCALPHA)
        pulse = 0.5 + 0.5 * math.sin(time * 3.2 + self.phase)
        for radius in range(28, 7, -4):
            alpha = int((5 + pulse * 7) * (1 - radius / 34))
            pygame.draw.circle(
                glow, (*self.definition.color, max(0, alpha)),
                (33, 33), radius,
            )
        surface.blit(glow, (center[0] - 33, center[1] - 33))
        pedestal = pygame.Surface((42, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(pedestal, (*self.definition.color, 40), pedestal.get_rect())
        surface.blit(pedestal, (self.x - 21, screen_y - 6))
        draw_powerup_icon(surface, self.definition, center, 30, time)


class PowerupManagerView:
    def draw(self, surface: pygame.Surface, camera_y: float, time: float) -> None:
        for item in self.items:
            item.draw(surface, camera_y, time)