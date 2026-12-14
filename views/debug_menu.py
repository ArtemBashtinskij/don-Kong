"""Просмотр анимаций по F3. Время и ввод принадлежат только этому экрану."""
import math

import pygame

from gui import draw_text, pixel_text, tile
from views.previews import catalog, isolated_random

GOLD = "#ffcf66"
MINT = "#72e8d2"
TEXT = "#edf3fb"
MUTED = "#a3b7d0"
DARK = "#0b1327"
PANEL = "#172843"
EDGE = "#31496a"


class DebugMenu:
    SPEEDS = (.25, .5, 1, 2, 4)
    EXIT = pygame.Rect(639, 14, 141, 32)
    TRACK = pygame.Rect(300, 482, 480, 20)
    STAGE = pygame.Rect(300, 118, 480, 360)
    BUTTONS = (pygame.K_COMMA, pygame.K_SPACE, pygame.K_PERIOD,
               pygame.K_MINUS, pygame.K_EQUALS, pygame.K_m)

    def __init__(self, config):
        with isolated_random():
            self.groups = catalog(config)
        self.names = list(self.groups)
        self.group = self.index = self.time = 0
        self.speed = 2
        self.paused = self.mirror = False
        self.sprite = pygame.Surface((200, 160), pygame.SRCALPHA)
        self.scene = pygame.Surface((800, 600))

    @property
    def clips(self):
        return self.groups[self.names[self.group]]

    @property
    def clip(self):
        return self.clips[self.index]

    def select(self, group, index=0):
        self.group = group % len(self.names)
        self.index = index % len(self.clips)
        self.time = 0

    def update(self, dt):
        if not self.paused:
            self.time = (self.time + dt * self.SPEEDS[self.speed]) % self.clip.seconds

    def tabs(self):
        for i, name in enumerate(self.names):
            yield pygame.Rect(20 + i*109, 61, 104, 35), name

    def rows(self):
        height = min(37, 413 // len(self.clips))
        for i, clip in enumerate(self.clips):
            yield pygame.Rect(20, 138 + i*height, 255, height-4), clip.name

    def buttons(self):
        labels = ("<", "Пуск" if self.paused else "Пауза", ">", "−", "+", "Зеркало")
        x = 300
        for label, width in zip(labels, (46, 110, 46, 50, 50, 138)):
            yield pygame.Rect(x, 511, width, 34), label
            x += width + 8

    def handle_event(self, event):
        if event.type == pygame.MOUSEWHEEL:
            self.select(self.group, self.index - event.y)
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.EXIT.collidepoint(event.pos):
                return True
            if self.TRACK.collidepoint(event.pos):
                self.time = (event.pos[0] - self.TRACK.x) / self.TRACK.w * self.clip.seconds
                self.paused = True
            for i, (rect, _) in enumerate(self.tabs()):
                if rect.collidepoint(event.pos):
                    self.select(i)
            for i, (rect, _) in enumerate(self.rows()):
                if rect.collidepoint(event.pos):
                    self.select(self.group, i)
            for key, (rect, _) in zip(self.BUTTONS, self.buttons()):
                if rect.collidepoint(event.pos):
                    self.press(key)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return True
            self.press(event.key)
        return False

    def press(self, key):
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.select(self.group + (1 if key == pygame.K_RIGHT else -1))
        elif key in (pygame.K_UP, pygame.K_DOWN):
            self.select(self.group, self.index + (1 if key == pygame.K_DOWN else -1))
        elif key == pygame.K_SPACE:
            self.paused = not self.paused
        elif key in (pygame.K_COMMA, pygame.K_PERIOD):
            self.paused = True
            count = math.ceil(self.clip.seconds * 60)
            frame = (round(self.time * 60) + (1 if key == pygame.K_PERIOD else -1)) % count
            self.time = frame / 60
        elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.speed = max(0, self.speed - 1)
        elif key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
            self.speed = min(len(self.SPEEDS)-1, self.speed + 1)
        elif key == pygame.K_m:
            self.mirror = not self.mirror
        elif key == pygame.K_r:
            self.time = 0

    def preview(self, surface):
        canvas = self.scene if self.clip.scene else self.sprite
        canvas.fill((0, 0, 0, 0))
        with isolated_random():
            detail = self.clip.render(canvas, self.time)
        if self.mirror:
            canvas = pygame.transform.flip(canvas, True, False)
        if self.clip.scene:
            image = pygame.transform.smoothscale(canvas, self.STAGE.size)
        else:
            surface.fill("#101c32", self.STAGE)
            for x in range(311, 780, 24):
                for y in range(130, 478, 24):
                    surface.fill(EDGE, (x, y, 2, 2))
            scale = 3 if self.names[self.group] in ("Герой", "Шляпы", "Бонусы") else 2
            image = pygame.transform.scale_by(canvas, scale)
        old = surface.get_clip()
        surface.set_clip(self.STAGE)
        surface.blit(image, image.get_rect(center=self.STAGE.center))
        surface.set_clip(old)
        if detail:
            draw_text(surface, detail, 16, MINT, (317, 131), bold=True)

    def draw(self, surface):
        surface.fill(DARK)
        pixel_text(surface, "АНИМАЦИИ", 21, GOLD, (21, 31))
        pixel_text(surface, "DEBUG", 12, MINT, (212, 31))
        status = "ПАУЗА" if self.paused else "ЦИКЛ"
        draw_text(surface, f"{status}    {self.SPEEDS[self.speed]}×    {self.time:.2f} / {self.clip.seconds:.2f} с",
                  16, TEXT, (616, 30), anchor="midright", bold=True)
        for items, selected in ((self.tabs(), self.group), (self.buttons(), 5 if self.mirror else -1),
                                ([(self.EXIT, "Esc   Закрыть")], -1)):
            for i, (rect, label) in enumerate(items):
                active = i == selected
                tile(surface, rect, MINT if active else PANEL, MINT if active else EDGE, "#060d1d")
                draw_text(surface, label, 16, DARK if active else TEXT, rect.center,
                          anchor="center", bold=True)
        draw_text(surface, f"СПИСОК     {self.index+1:02d} / {len(self.clips):02d}",
                  14, MUTED, (25, 111), bold=True)
        for i, (rect, label) in enumerate(self.rows()):
            active = i == self.index
            if active:
                tile(surface, rect, GOLD, "#ffdf89", "#8c522c")
            draw_text(surface, f"{i+1:02d}", 14, DARK if active else MUTED,
                      (31, rect.centery), anchor="midleft")
            draw_text(surface, label, 16, DARK if active else TEXT,
                      (61, rect.centery), anchor="midleft", bold=True)
        tile(surface, self.STAGE.inflate(6, 6), PANEL, EDGE, "#060d1d")
        self.preview(surface)
        x = round(self.TRACK.width * self.time / self.clip.seconds)
        surface.fill(EDGE, (300, 490, 480, 4))
        surface.fill(MINT, (300, 490, x, 4))
        surface.fill(GOLD, (296+x, 485, 8, 14))
        draw_text(surface, "← →  раздел     ↑ ↓  выбор     Пробел  пауза     ,  .  шаг     − +  скорость     M  зеркало     R  сначала",
                  15, MUTED, (400, 574), anchor="center")
