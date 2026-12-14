"""Секретный танец на крыше. Время сцены измеряется в секундах."""
import math

import pygame

from assets import load_kong_sprite, pixel_sprite
from views.hats import hat_sprite
from views.skyline import label, scene

CODE = (pygame.K_UP, pygame.K_UP, pygame.K_DOWN, pygame.K_DOWN,
        pygame.K_LEFT, pygame.K_RIGHT, pygame.K_LEFT, pygame.K_RIGHT,
        pygame.K_b, pygame.K_a)
FLOOR = 446


class Dance:
    def __init__(self, backdrop):
        self.time = 0.0
        self.boss = [*backdrop.kong_frames, load_kong_sprite("don_kong_stompL).png", 4),
                     load_kong_sprite("don_kong_stompR).png", 4)]
        self.hats = [hat_sprite(hat) for hat in backdrop.config.hats]
        self.lights = pygame.Surface((800, FLOOR), pygame.SRCALPHA)

    def draw(self, surface):
        scene(surface, self.time, "menu")
        beat = self.time * 2
        phase = math.tau * beat
        self.lights.fill((0, 0, 0, 0))
        for side, color in [(-1, (74, 226, 255, 40)), (1, (255, 103, 176, 44))]:
            x = 400 + side * 245
            target = 400 + side * round(130 + 110 * math.sin(phase / 8))
            pygame.draw.polygon(self.lights, color, [(x-9, 0), (x+9, 0),
                                                      (target+126, FLOOR), (target-126, FLOOR)])
        surface.blit(self.lights, (0, 0))
        label(surface, "ЛУННАЯ ПОХОДКА", 25, 38, "#ffe7a4", True)
        surface.fill("#0a0a23", (0, FLOOR, 800, 154))
        for i in range(-9, 10):
            x = 400 + i * 48
            pygame.draw.line(surface, "#643c86", (x, FLOOR), (400+i*96, 540), 2)
        for y in (456, 470, 489, 513, 540):
            surface.fill("#643c86", (0, y, 800, 2))
        surface.fill("#ff93b9", (0, FLOOR, 800, 4))
        for i in range(40):
            h = round(6 + 17 * (1 + math.sin(phase + i * 0.71)))
            surface.fill("#ff9a87" if i % 4 < 2 else "#6adfe6", (20*i+2, 540-h, 16, h))
        label(surface, "Esc или щелчок мыши — вернуться в меню", 572, 16, "#c8e1eb")
        for i in range(6):
            side = -1 if i < 3 else 1
            wave = math.sin(phase / 4 + i * 1.7)
            x = 400 + side * round(330 + 12 * wave)
            y = 142 + i % 3 * 119 + round(14 * math.cos(phase / 4 + i))
            hat = pygame.transform.rotozoom(self.hats[i % len(self.hats)], wave * 22, 1.65)
            surface.blit(hat, hat.get_rect(center=(x, y)))
        self._moonwalk(surface, beat)
        self._duet(surface, beat)

    def _moonwalk(self, surface, beat):
        # Четыре доли скользим спиной вперёд, затем две доли топаем.
        bar = beat % 12
        step = bar % 6
        direction = 1 if bar < 6 else -1
        x = 300 + direction * round(62 * (min(step, 4) / 2 - 1))
        lift = math.sin(math.pi * (beat % 1))
        pygame.draw.ellipse(surface, "#050619", (x-87, FLOOR-5, 174, 13))
        if step < 4:
            frame = self.boss[3 if direction > 0 else 4]
            # Опорная стопа остаётся на полу, вторая скользит на носке.
            foot = int(beat) % 2
            surface.blit(frame, (x-96, FLOOR-144), (0, 0, 192, 112))
            for i in range(2):
                dx = round(direction * lift * (9 if i == foot else -9))
                dy = round(9 * lift) if i == foot else 0
                surface.blit(frame, (x-96+96*i+dx, FLOOR-32-dy), (96*i, 112, 96, 32))
        else:
            frame = self.boss[(5, 1, 6, 2)[int(step * 2) % 4]]
            surface.blit(frame, frame.get_rect(midbottom=(x, FLOOR-round(12*lift))))

    def _duet(self, surface, beat):
        frames = (2, 3, 4, 3, 2, 3, 4, 1, 6, 7, 6, 7, 8, 9, 10, 11, 12, 11, 10, 9, 8, 7, 6, 1)
        frame = frames[int(beat * 4) % len(frames)]
        x = 546 + round(24 * math.sin(math.pi * beat / 2))
        y = FLOOR - round(10 * math.sin(math.pi * beat) ** 2)
        hero = pixel_sprite(f"Carleone/Carleone{frame}.png", 96, beat % 4 < 2)
        pygame.draw.ellipse(surface, "#050619", (x-44, FLOOR-4, 88, 10))
        surface.blit(hero, hero.get_rect(midbottom=(x, y)))
        # Обе головки образуют площадку под лапами кота.
        top = y - 143 - round(8 * math.sin(math.tau * beat))
        hammer = pixel_sprite("Hammer/Hammer.png", 64)
        for side in (-1, 1):
            hx = x + side * 37
            surface.fill("#190f23", (hx-5, top+40, 10, y-52-top))
            pygame.draw.line(surface, "#eeb694", (x+side*22, y-52), (hx, y-60), 8)
            surface.blit(hammer, hammer.get_rect(midtop=(hx, top)))
        cat = pixel_sprite("Cat/Cat.png", 96, beat % 8 >= 4)
        hop = round(24 * math.sin(math.pi * (beat % 2)) ** 2) if beat % 2 < 1 else 0
        surface.blit(cat, cat.get_rect(midbottom=(x, top+6-hop)))
