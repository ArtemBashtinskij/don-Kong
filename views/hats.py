from __future__ import annotations
from game_config import HatDefinition

import math
import pygame
from assets import custom_sprite
from settings import HEIGHT
_SPRITE_CACHE: dict[tuple[str, str], pygame.Surface] = {}

def _base_sprite(definition: HatDefinition) -> pygame.Surface:
    surface = pygame.Surface((46, 30), pygame.SRCALPHA)
    body = definition.body
    highlight = definition.highlight
    dark = definition.dark
    band = definition.band

    pygame.draw.ellipse(surface, (*dark, 160), (1, 18, 44, 12))
    pygame.draw.ellipse(surface, (18, 15, 20), (1, 14, 44, 14))
    pygame.draw.ellipse(surface, body, (2, 14, 42, 12))
    pygame.draw.ellipse(surface, highlight, (5, 15, 34, 4))
    crown = [(12, 19), (13, 7), (17, 2), (29, 2), (33, 7), (34, 19)]
    pygame.draw.polygon(
        surface, (18, 15, 20), [(x - 1, y + 1) for x, y in crown]
    )
    pygame.draw.polygon(surface, body, crown)
    pygame.draw.polygon(surface, highlight, [
        (15, 7), (18, 4), (26, 4), (28, 7), (26, 9), (17, 9),
    ])
    pygame.draw.line(surface, dark, (22, 3), (24, 6), 2)
    pygame.draw.rect(surface, band, (13, 14, 21, 5))
    pygame.draw.rect(surface, (118, 81, 32), (21, 12, 7, 8), border_radius=1)
    pygame.draw.rect(surface, (255, 224, 132), (23, 14, 3, 4))
    pygame.draw.line(surface, (255, 231, 169), (15, 8), (15, 12), 1)
    if definition.effect == "death":
        for eye_x in (18, 28):
            pygame.draw.circle(surface, (52, 8, 12), (eye_x, 10), 3)
            pygame.draw.circle(surface, (232, 85, 77), (eye_x, 10), 2)
            pygame.draw.circle(surface, (255, 197, 142), (eye_x - 1, 9), 1)
    return surface

def _ghost_sprite(definition: HatDefinition) -> pygame.Surface:
    surface = pygame.Surface((52, 36), pygame.SRCALPHA)
    body = (*definition.body, 118)
    highlight = (*definition.highlight, 155)
    dark = (*definition.dark, 78)
    band = (*definition.band, 125)

    pygame.draw.ellipse(surface, dark, (1, 18, 50, 15))
    pygame.draw.ellipse(surface, body, (2, 14, 48, 14))
    pygame.draw.ellipse(surface, highlight, (6, 15, 36, 4))
    crown = [(12, 20), (14, 7), (19, 1), (32, 1), (38, 7), (40, 20)]
    pygame.draw.polygon(surface, body, crown)
    pygame.draw.polygon(surface, highlight, [
        (17, 8), (21, 4), (30, 4), (33, 8), (29, 10), (20, 10),
    ])
    pygame.draw.rect(surface, band, (13, 14, 26, 5))
    pygame.draw.polygon(surface, (*definition.body, 75), [
        (4, 24), (12, 24), (12, 30), (19, 25),
        (26, 31), (32, 24), (47, 25), (45, 32), (5, 33),
    ])
    pygame.draw.circle(surface, (220, 247, 236, 180), (18, 16), 2)
    pygame.draw.circle(surface, (220, 247, 236, 180), (32, 16), 2)
    return surface

def _jumping_sprite(definition: HatDefinition) -> pygame.Surface:
    surface = pygame.Surface((50, 40), pygame.SRCALPHA)
    surface.blit(_base_sprite(definition), (2, 0))
    for x in (18, 29):
        for offset in range(0, 7, 2):
            pygame.draw.line(
                surface, (225, 203, 158),
                (x, 27 + offset),
                (x + (2 if offset % 4 else -2), 29 + offset), 1,
            )
        pygame.draw.ellipse(surface, (74, 62, 48), (x - 6, 34, 12, 4))
    return surface

def hat_sprite(definition: HatDefinition, shape: str = "normal") -> pygame.Surface:
    from hats import SHAPE_NAMES
    shape = shape if shape in SHAPE_NAMES else "normal"
    cache_key = (definition.key, shape)
    cached = _SPRITE_CACHE.get(cache_key)
    if cached is not None:
        return cached

    if shape == "ghost":
        surface = _ghost_sprite(definition)
    elif shape == "jumping":
        surface = _jumping_sprite(definition)
    else:
        surface = _base_sprite(definition)
        if shape == "double":
            surface = pygame.transform.smoothscale(surface, (69, 30))
            pygame.draw.line(surface, (28, 22, 25), (34, 12), (34, 28), 1)
            pygame.draw.line(surface, definition.highlight, (35, 14), (35, 24), 1)
    surface = (custom_sprite(f"hats/{definition.key}.png", surface.get_size())
               or custom_sprite("hat.png", surface.get_size()) or surface)
    _SPRITE_CACHE[cache_key] = surface
    return surface


class HatView:
    def draw(self, surface: pygame.Surface, camera_y: float = 0.0) -> None:
        if not self.alive:
            return
        base_y = self.y - camera_y
        screen_y = base_y - self.lift
        if screen_y < -80 or screen_y > HEIGHT + 80:
            return

        shadow_alpha = max(30, int(95 - self.lift * 0.9))
        shadow_width = max(16, int(self.width * 0.8))
        shadow = pygame.Surface((shadow_width, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, shadow_alpha), shadow.get_rect())
        surface.blit(shadow, (self.x - shadow_width / 2, base_y - 4))

        if self.state == "walking":
            bob = abs(math.sin(self.time * 8.5)) * 2.0
            slope_deg = math.degrees(
                math.atan2(self.beam.slant, max(1.0, self.beam.width))
            )
            angle = (
                math.sin(self.time * 8.0) * 4.0
                + self.direction * 2.0
                - slope_deg
            )
            if self.shape == "ghost":
                bob = math.sin(self.time * 2.7) * 4.0
                angle = math.sin(self.time * 2.2) * 5.0
            if self.shape == "jumping" and self.lift > 1.0:
                bob = math.sin(self.time * 12.0) * 1.5
        else:
            bob = 0.0
            angle = self.rotation

        sprite = hat_sprite(self.definition, self.shape)
        if self.state == "falling":
            for index, alpha in ((1, 90), (2, 45)):
                trail = pygame.Surface((8, 8), pygame.SRCALPHA)
                pygame.draw.circle(
                    trail, (240, 191, 104, alpha), (4, 4), max(1, 4 - index)
                )
                surface.blit(trail, (
                    self.x - self.direction * index * 11 - 4,
                    screen_y - 14 - index * 7,
                ))

        if self.definition.effect == "fire" and self.state == "walking":
            self._draw_fire_aura(surface, screen_y)
        elif self.definition.effect == "electric":
            self._draw_electric_aura(surface, screen_y)
        elif self.definition.effect == "slime" and self.state == "walking":
            self._draw_slime_drip(surface, screen_y)
        elif self.definition.effect == "death":
            aura = pygame.Surface((self.width + 26, 42), pygame.SRCALPHA)
            pygame.draw.ellipse(aura, (8, 8, 13, 90), aura.get_rect())
            surface.blit(aura, (self.x - aura.get_width() / 2, screen_y - 36))

        image = pygame.transform.rotozoom(sprite, angle, 1.0)
        if self.definition.effect == "glitch":
            jitter = math.sin(self.time * 23 + self.glitch_seed) * 3.0
            ghost = image.copy()
            ghost.set_alpha(70)
            surface.blit(ghost, ghost.get_rect(
                center=(round(self.x + 4),
                        round(screen_y - image.get_height() / 2 + 1)),
            ))
            tinted = image.copy()
            tinted.fill((65, 255, 205), special_flags=pygame.BLEND_RGB_ADD)
            tinted.set_alpha(70)
            surface.blit(tinted, tinted.get_rect(
                center=(round(self.x - 4),
                        round(screen_y - image.get_height() / 2 + 1)),
            ))
        else:
            jitter = 0.0
        center = (
            round(self.x + jitter),
            round(screen_y - image.get_height() / 2 + 1 - bob),
        )
        surface.blit(image, image.get_rect(center=center))

        if self.definition.effect == "glitch":
            line_y = round(screen_y - 20 + math.sin(self.time * 17) * 8)
            pygame.draw.line(
                surface, (255, 90, 220),
                (round(self.x - self.width / 2), line_y),
                (round(self.x + self.width / 2), line_y), 1,
            )

    def _draw_fire_aura(self, surface, screen_y):
        for index in range(4):
            phase = self.time * 13 + index * 1.7
            flame_x = self.x - 16 + index * 10
            height = 8 + int(3 + 3 * math.sin(phase))
            pygame.draw.polygon(surface, (230, 90, 37), [
                (round(flame_x - 4), round(screen_y - 3)),
                (round(flame_x), round(screen_y - 19 - height)),
                (round(flame_x + 4), round(screen_y - 3)),
            ])
            pygame.draw.circle(
                surface, (255, 210, 103),
                (round(flame_x), round(screen_y - 9 - height // 2)), 1,
            )

    def _draw_electric_aura(self, surface, screen_y):
        points = []
        for index in range(7):
            angle = self.time * 8 + index * math.tau / 7
            radius = self.width * 0.62 + math.sin(self.time * 15 + index) * 5
            points.append((
                round(self.x + math.cos(angle) * radius),
                round(screen_y - 15 + math.sin(angle) * radius * 0.7),
            ))
        pygame.draw.lines(surface, (110, 205, 255), True, points, 1)
        pygame.draw.circle(
            surface, (230, 251, 255),
            (round(self.x + math.sin(self.time * 17) * 8),
             round(screen_y - 18)), 2,
        )

    def _draw_slime_drip(self, surface, screen_y):
        for index in range(3):
            drip_x = self.x - 12 + index * 12
            length = 5 + int(3 + 3 * math.sin(self.time * 5 + index))
            pygame.draw.line(
                surface, (63, 103, 55),
                (round(drip_x), round(screen_y - 8)),
                (round(drip_x), round(screen_y + length)), 2,
            )
            pygame.draw.circle(
                surface, (94, 144, 76),
                (round(drip_x), round(screen_y + length + 1)), 2,
            )


class HatManagerView:
    def draw(self, surface: pygame.Surface, camera_y: float = 0.0) -> None:
        for hat in self.hats:
            hat.draw(surface, camera_y)
