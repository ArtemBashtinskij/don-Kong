"""Ночная панорама для титульного и финального экранов."""
from functools import lru_cache
import math
import random

import pygame

from assets import arcade, font


@lru_cache(maxsize=3)
def skyline(theme):
    rng = random.Random(37)
    sky = pygame.Surface((800, 600))
    horizon = pygame.Color("#943652" if theme == "lost" else "#37627e")
    for y in range(600):
        sky.fill(pygame.Color("#080c21").lerp(horizon, min(1, y / 450)), (0, y, 800, 1))
    for _ in range(140):
        sky.fill("#95b6ca", (rng.randrange(800), rng.randrange(360), 2, 1))
    sun = pygame.Color("#ff966e" if theme == "lost" else "#ffe095")
    for r in range(140, 99, -1):
        layer = pygame.Surface((2*r, 2*r), pygame.SRCALPHA)
        pygame.draw.circle(layer, (*sun[:3], 3), (r, r), r)
        sky.blit(layer, (400-r, 148-r))
    for dy in range(-98, 99):
        if dy > 26 and dy % 11 < dy // 14:
            continue
        w = round(math.sqrt(99**2 - dy**2))
        sky.fill(sun.lerp(pygame.Color("#ff654f"), (dy+98)/220), (400-w, 148+dy, w*2, 1))
    for depth, color in enumerate(("#253353", "#15203c", "#090e20")):
        x = -10
        while x < 800:
            w = rng.randrange(34, 79)
            y = rng.randrange(235, 380) + depth * 65 - int(abs(400-x)*0.28)
            sky.fill(color, (x, y, w, 600-y))
            sky.fill(color, (x+8, y-12, w//2, 14))
            if rng.random() < 0.6:
                sky.fill(color, (x+16, y-52, 2, 52))
                sky.fill("#ff7865", (x+15, y-52, 4, 4))
            for row in range(y+8, 552, 13):
                for col in range(x+6, x+w-6, 9):
                    if rng.random() < 0.28:
                        sky.fill(rng.choice(("#48617a", "#b38460", "#456484")), (col, row, 4, 6))
            x += w-1
    sky.fill("#090e20", (0, 545, 800, 55))
    return sky


def scene(surface, time, theme):
    surface.blit(skyline(theme), (0, 0))
    for i in range(38):
        x = (137*i + round(7*math.sin(time+i))) % 800
        y = (73*i - int(time*(9+i%13))) % 600
        surface.fill("#ffd487", (x, y, 2, 2+i%3))


def label(surface, text, y, size, color, shadow=False):
    display = size >= 19
    face = arcade(min(round(size * 0.81), 704 // len(text))) if display else font(size, True)
    image = face.render(text, not display, color)
    rect = image.get_rect(center=(400, y))
    if shadow:
        for dy, ink in ((6, "#080d19"), (3, "#883732")):
            surface.blit(face.render(text, not display, ink), rect.move(0, dy))
    surface.blit(image, rect)


def title_screen(surface, time):
    scene(surface, time, "title")
    # Фетровая шляпа на фоне луны.
    hat = pygame.Surface((180, 110), pygame.SRCALPHA)
    pygame.draw.ellipse(hat, "#100f26", (3, 63, 174, 36))
    pygame.draw.polygon(hat, "#100f26", [(34, 78), (49, 16), (90, 23), (134, 13), (147, 78)])
    pygame.draw.polygon(hat, "#df4f46", [(38, 53), (143, 53), (146, 70), (35, 70)])
    hat.fill("#ffd47b", (110, 53, 12, 17))
    image = pygame.transform.rotozoom(hat, 10+3*math.sin(time), 1)
    surface.blit(image, image.get_rect(center=(400, 139+round(5*math.sin(time*2)))))
    label(surface, "DON KONG", 278, 86, "#ffe8ac", True)
    label(surface, "Ш Л Я П Н А Я   Л И Х О Р А Д К А", 352, 19, "#fff0ce", True)
    label(surface, "Поднимись на 100 метров и спаси кошку Вито Корлеоне!", 414, 16, "#c8e1eb")
    from gui import tile
    tile(surface, pygame.Rect(228, 470, 344, 54), "#ffcb68", "#fff2ad", "#bd552f")
    label(surface, "ENTER   /   НАЧАТЬ", 497, 20, "#12172c")
    label(surface, "Пробел или щелчок мыши", 560, 14, "#a4bbcb")
