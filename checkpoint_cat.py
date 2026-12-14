"""Кошка Вито Корлеоне ждёт на вершине башни."""

import math

import pygame
from assets import custom_sprite, pixel_sprite


def draw_cat(surface: pygame.Surface, x: int, y: int, time: float) -> None:
    """Рисует кошку в экранных координатах относительно лап."""
    sprite = custom_sprite("cat.png", (36, 28))
    if sprite is not None:
        surface.blit(sprite, sprite.get_rect(midbottom=(x, y)))
        return
    fur = (239, 137, 62)
    cream = (255, 230, 177)
    dark = (52, 33, 48)
    sway = round(4 * math.sin(time * 3))
    tail = [(x + 4, y - 3), (x + 12, y - 5), (x + 13, y - 12),
            (x + 13 + sway, y - 16)]
    pygame.draw.lines(surface, dark, False, tail, 6)
    pygame.draw.lines(surface, fur, False, tail, 4)
    pygame.draw.circle(surface, cream, tail[-1], 2)
    pygame.draw.ellipse(surface, dark, (x - 8, y - 16, 18, 17))
    pygame.draw.ellipse(surface, fur, (x - 7, y - 15, 16, 15))
    pygame.draw.ellipse(surface, cream, (x - 5, y - 11, 9, 11))
    for side in (-1, 1):
        ear = x + side * 7
        pygame.draw.polygon(surface, fur, [(ear, y - 17), (ear, y - 26),
                                           (x, y - 20)])
        pygame.draw.ellipse(surface, cream, (x + side * 4 - 3, y - 3, 6, 3))
    pygame.draw.ellipse(surface, fur, (x - 9, y - 22, 18, 13))
    for offset in (-4, 4):
        height = 1 if time % 3 < 0.14 else 3
        surface.fill(dark, (x + offset - 1, y - 17, 2, height))
    pygame.draw.ellipse(surface, cream, (x - 4, y - 14, 8, 4))
    surface.fill(dark, (x - 1, y - 14, 2, 2))


def draw_goal_cat(surface, x, y, time):
    """Показывает кошку на вершине и в справке, поддерживает прежний cat.png."""
    sprite = custom_sprite("goal_cat.png", (40, 40)) or custom_sprite("cat.png", (40, 40))
    if sprite is None:
        try:
            sprite = pixel_sprite("Cat/Cat.png", 40)
        except (OSError, pygame.error):
            draw_cat(surface, x, y, time)
            return
    surface.blit(sprite, sprite.get_rect(midbottom=(x, y)))
