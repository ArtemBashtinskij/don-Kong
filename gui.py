"""Интерфейс: главное меню, настройки, пауза, финальные экраны и HUD."""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame

from assets import font, load_kong_sprite
from game_config import GameConfig, HatDefinition
from hats import EFFECT_NAMES, SHAPE_NAMES
from views.hats import hat_sprite
from views.powerups import draw_powerup_icon
from settings import DIFFICULTIES, HEIGHT, WIDTH, Settings

if TYPE_CHECKING:  # pragma: no cover
    from game import Game

# --------------------------------------------------------------------- theme
INK = (8, 13, 22)
PANEL = (18, 27, 40)
PANEL_LIGHT = (26, 38, 54)
CREAM = (240, 231, 210)
MUTED = (145, 157, 168)
GOLD = (244, 194, 94)
GOLD_LIGHT = (255, 229, 154)
GOLD_DARK = (143, 94, 37)
RED = (204, 67, 70)
RED_DARK = (104, 31, 40)
TEAL = (86, 166, 176)


# ------------------------------------------------------------------- helpers
def draw_text(
    surface: pygame.Surface,
    text: str,
    size: int,
    color: tuple[int, int, int],
    pos: tuple[int, int],
    *,
    anchor: str = "topleft",
    bold: bool = False,
    shadow: tuple[int, int, int] | None = None,
    shadow_offset: tuple[int, int] = (2, 2),
    alpha: int = 255,
) -> pygame.Rect:
    image = font(size, bold).render(text, True, color)
    if alpha < 255:
        image.set_alpha(alpha)
    rect = image.get_rect()
    setattr(rect, anchor, pos)
    if shadow is not None:
        shadow_image = font(size, bold).render(text, True, shadow)
        if alpha < 255:
            shadow_image.set_alpha(alpha)
        shadow_rect = shadow_image.get_rect()
        setattr(
            shadow_rect,
            anchor,
            (pos[0] + shadow_offset[0], pos[1] + shadow_offset[1]),
        )
        surface.blit(shadow_image, shadow_rect)
    surface.blit(image, rect)
    return rect


def draw_alpha_rect(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: tuple[int, int, int],
    alpha: int,
    radius: int = 0,
    border: int = 0,
    border_color: tuple[int, int, int] | None = None,
) -> None:
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(
        layer,
        (*color, alpha),
        layer.get_rect(),
        width=border,
        border_radius=radius,
    )
    if border and border_color is not None:
        pygame.draw.rect(
            layer,
            (*border_color, min(255, alpha + 30)),
            layer.get_rect(),
            width=border,
            border_radius=radius,
        )
    surface.blit(layer, rect.topleft)


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    *,
    alpha: int = 238,
    radius: int = 10,
    border: int = 2,
) -> None:
    # Тень.
    shadow = pygame.Surface((rect.width + 18, rect.height + 18), pygame.SRCALPHA)
    pygame.draw.rect(
        shadow, (0, 0, 0, 120), (9, 9, rect.width, rect.height), border_radius=radius
    )
    surface.blit(shadow, (rect.x - 9, rect.y - 9))
    draw_alpha_rect(
        surface,
        rect,
        PANEL,
        alpha,
        radius=radius,
        border=border,
        border_color=(83, 100, 113),
    )
    # Внутренняя золотая рамка.
    inner = rect.inflate(-10, -10)
    draw_alpha_rect(surface, inner, (0, 0, 0), 0, radius=max(1, radius - 4), border=1, border_color=GOLD_DARK)


def draw_chevron(
    surface: pygame.Surface,
    center: tuple[int, int],
    direction: int,
    color: tuple[int, int, int],
    size: int = 5,
) -> None:
    x, y = center
    points = [
        (x - direction * size, y - size),
        (x + direction * size, y),
        (x - direction * size, y + size),
    ]
    pygame.draw.lines(surface, color, False, points, 2)


def draw_menu_button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    index: int,
    selected: bool,
    time: float,
    *,
    compact: bool = False,
) -> None:
    hover_pulse = 0.5 + 0.5 * math.sin(time * 3.2 + index * 0.4)
    if selected:
        glow = pygame.Surface((rect.width + 18, rect.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(
            glow,
            (*GOLD, int(30 + hover_pulse * 25)),
            glow.get_rect(),
            border_radius=10,
        )
        surface.blit(glow, (rect.x - 9, rect.y - 8))
        pygame.draw.rect(surface, GOLD, rect, border_radius=5)
        pygame.draw.rect(surface, GOLD_LIGHT, (rect.x, rect.y, rect.width, 2), border_radius=2)
        text_color = INK
        accent_color = RED_DARK
    else:
        draw_alpha_rect(
            surface,
            rect,
            PANEL_LIGHT,
            205,
            radius=5,
            border=1,
            border_color=(65, 82, 96),
        )
        pygame.draw.rect(surface, (136, 93, 45), (rect.x, rect.y, 3, rect.height))
        text_color = CREAM
        accent_color = GOLD

    text_size = 17 if compact else 20
    draw_text(
        surface,
        label,
        text_size,
        text_color,
        (rect.x + (20 if compact else 26), rect.centery),
        anchor="midleft",
        bold=selected,
    )
    # Номер и стрелка.
    if not compact:
        draw_text(
            surface,
            f"{index + 1:02d}",
            12,
            accent_color if selected else MUTED,
            (rect.right - 42, rect.centery),
            anchor="midright",
            bold=True,
            alpha=180,
        )
    draw_chevron(
        surface,
        (rect.right - 20, rect.centery),
        1,
        accent_color,
        size=4 if compact else 5,
    )


_MINI_HAT_CACHE: dict[tuple[str, int, int], pygame.Surface] = {}


def draw_hat_icon(
    surface: pygame.Surface,
    definition: HatDefinition,
    x: int,
    y: int,
    width: int = 23,
    height: int = 15,
) -> None:
    key = (definition.key, width, height)
    sprite = _MINI_HAT_CACHE.get(key)
    if sprite is None:
        sprite = pygame.transform.scale(hat_sprite(definition), (width, height))
        _MINI_HAT_CACHE[key] = sprite
    surface.blit(sprite, (x, y))


def draw_golden_hat(surface: pygame.Surface, x: int, y: int, scale: float = 1.0) -> None:
    """Большая золотая шляпа для победного экрана."""
    w = int(52 * scale)
    h = int(32 * scale)
    pygame.draw.ellipse(surface, (151, 99, 34), (x - w // 2, y + 4, w, h // 2))
    pygame.draw.ellipse(surface, GOLD, (x - w // 2, y, w, h // 2))
    crown = [
        (x - int(14 * scale), y + h // 2),
        (x - int(11 * scale), y - h // 2),
        (x + int(10 * scale), y - h // 2),
        (x + int(14 * scale), y + h // 2),
    ]
    pygame.draw.polygon(surface, GOLD, crown)
    pygame.draw.polygon(
        surface,
        GOLD_LIGHT,
        [
            (x - int(4 * scale), y - int(12 * scale)),
            (x + int(8 * scale), y - int(12 * scale)),
            (x + int(10 * scale), y + int(3 * scale)),
            (x + int(2 * scale), y + int(3 * scale)),
        ],
    )
    pygame.draw.line(surface, (127, 77, 27), (x - int(12 * scale), y + int(8 * scale)), (x + int(12 * scale), y + int(8 * scale)), max(1, int(3 * scale)))


# --------------------------------------------------------------- background
class MenuBackdrop:
    def __init__(self, config: GameConfig) -> None:
        self.config = config
        self.time = 0.0
        self.background = self._build()
        self.kong_frames = [
            load_kong_sprite("idle.png", 4),
            load_kong_sprite("don_kong_smile.png", 4),
            load_kong_sprite("don_kong_angry.png", 4),
            load_kong_sprite("don_kong_left).png", 4),
            load_kong_sprite("don_kong_right).png", 4),
        ]
        self.kong_sequence = (
            (0, 2.6),
            (1, 1.4),
            (0, 2.2),
            (3, 0.16),
            (0, 0.12),
            (4, 0.16),
            (0, 1.4),
            (2, 0.45),
            (1, 0.7),
        )
        self.floating_hats = [
            (110, 130, 0, 0.45, 0.4),
            (300, 92, 2, 1.8, 0.33),
            (515, 126, 1, 3.4, 0.3),
            (694, 278, 3, 4.9, 0.38),
            (462, 424, 1, 2.3, 0.28),
        ]

    def _build(self) -> pygame.Surface:
        surface = pygame.Surface((WIDTH, HEIGHT)).convert()
        for y in range(HEIGHT):
            ratio = y / (HEIGHT - 1)
            color = (
                int(7 + 11 * ratio),
                int(13 + 16 * ratio),
                int(24 + 18 * ratio),
            )
            pygame.draw.line(surface, color, (0, y), (WIDTH, y))

        # Луна.
        glow = pygame.Surface((300, 300), pygame.SRCALPHA)
        for radius in range(145, 25, -7):
            alpha = max(0, int((145 - radius) * 0.16))
            pygame.draw.circle(glow, (240, 205, 138, alpha), (150, 150), radius)
        surface.blit(glow, (600 - 150, 118 - 150))
        pygame.draw.circle(surface, (244, 218, 161), (600, 118), 51)
        pygame.draw.circle(surface, (218, 184, 119), (584, 103), 10)

        # Город.
        rng = random.Random(8)
        x = -30
        while x < WIDTH + 40:
            width = rng.randint(34, 82)
            height = rng.randint(80, 280)
            rect = pygame.Rect(x, HEIGHT - 58 - height, width, height)
            pygame.draw.rect(surface, (12, 20, 33), rect)
            pygame.draw.rect(surface, (25, 37, 53), rect, 1)
            for wy in range(rect.top + 12, rect.bottom - 8, 19):
                for wx in range(rect.left + 8, rect.right - 5, 15):
                    if rng.random() < 0.3:
                        pygame.draw.rect(surface, (154, 120, 64), (wx, wy, 3, 5))
            x += width + rng.randint(5, 22)

        # Декоративные лучи.
        rays = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for index in range(9):
            angle = math.radians(198 + index * 14)
            end = (WIDTH // 2 + int(math.cos(angle) * 720), HEIGHT // 2 + int(math.sin(angle) * 720))
            pygame.draw.line(rays, (*GOLD, 6), (WIDTH // 2, HEIGHT // 2), end, 2)
        surface.blit(rays, (0, 0))

        # Виньетка и рамка.
        vignette = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for index in range(50):
            alpha = int(index * 2.4)
            pygame.draw.rect(
                vignette,
                (0, 0, 0, alpha),
                (index, index, WIDTH - index * 2, HEIGHT - index * 2),
                width=1,
            )
        surface.blit(vignette, (0, 0))
        pygame.draw.rect(surface, (117, 90, 54), (20, 20, WIDTH - 40, HEIGHT - 40), 1)
        pygame.draw.rect(surface, (49, 60, 72), (25, 25, WIDTH - 50, HEIGHT - 50), 1)

        # Лампочки по верхней кромке.
        for x in range(52, WIDTH - 40, 34):
            pygame.draw.circle(surface, (114, 82, 43), (x, 34), 3)
            pygame.draw.circle(surface, (242, 202, 117), (x, 34), 2)
        return surface

    def update(self, dt: float) -> None:
        self.time += dt

    def _kong_frame(self) -> pygame.Surface:
        total = sum(duration for _, duration in self.kong_sequence)
        cursor = self.time % total
        for index, duration in self.kong_sequence:
            if cursor < duration:
                return self.kong_frames[index]
            cursor -= duration
        return self.kong_frames[0]

    def draw(self, surface: pygame.Surface, dim: int = 0, kong: bool = True) -> None:
        surface.blit(self.background, (0, 0))

        # Парящие шляпы.
        for index, (x, y, variant, phase, speed) in enumerate(self.floating_hats):
            bob = math.sin(self.time * speed + phase) * 13
            angle = math.sin(self.time * speed * 0.7 + phase) * 10
            definition = self.config.hats[variant % len(self.config.hats)]
            image = hat_sprite(definition).copy()
            image.set_alpha(82 if index % 2 == 0 else 55)
            image = pygame.transform.rotozoom(image, angle, 1.15)
            surface.blit(image, (x - image.get_width() / 2, y + bob - image.get_height() / 2))

        if kong:
            frame = self._kong_frame()
            bob = math.sin(self.time * 1.7) * 3
            glow = pygame.Surface((270, 210), pygame.SRCALPHA)
            pygame.draw.ellipse(glow, (236, 171, 86, 18 + int(7 * (0.5 + 0.5 * math.sin(self.time * 2)))), (20, 30, 230, 160))
            surface.blit(glow, (558, 352))
            rect = frame.get_rect(midbottom=(650, 572 + bob))
            surface.blit(frame, rect)

        if dim > 0:
            veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            veil.fill((3, 7, 13, dim))
            surface.blit(veil, (0, 0))


# ------------------------------------------------------------------ меню
class MainMenu:
    LABELS = (
        ("Играть", "play"),
        ("Шляпы", "hats"),
        ("Способности", "powerups"),
        ("Настройки", "settings"),
        ("Управление", "controls"),
        ("Выход", "quit"),
    )

    def __init__(self, backdrop: MenuBackdrop, sound: Callable[[str], None]) -> None:
        self.backdrop = backdrop
        self.sound = sound
        self.selected = 0
        self.time = 0.0
        self._rects = [
            pygame.Rect(64, 264 + index * 45, 326, 40)
            for index in range(len(self.LABELS))
        ]

    def update(self, dt: float) -> None:
        self.time += dt

    def _choose(self, action: str) -> str:
        self.sound("select")
        return action

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % len(self.LABELS)
                self.sound("move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % len(self.LABELS)
                self.sound("move")
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self._choose(self.LABELS[self.selected][1])
            elif event.key == pygame.K_ESCAPE:
                return self._choose("quit")
        elif event.type == pygame.MOUSEMOTION:
            for index, rect in enumerate(self._rects):
                if rect.collidepoint(event.pos):
                    self.selected = index
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, rect in enumerate(self._rects):
                if rect.collidepoint(event.pos):
                    self.selected = index
                    return self._choose(self.LABELS[index][1])
        return None

    def draw(self, surface: pygame.Surface) -> None:
        self.backdrop.draw(surface, kong=True)

        draw_text(
            surface,
            "DON KONG",
            74,
            GOLD,
            (62, 62),
            bold=True,
            shadow=RED_DARK,
            shadow_offset=(5, 5),
        )
        draw_text(
            surface,
            "ШЛЯПНАЯ  ЛИХОРАДКА",
            26,
            RED,
            (68, 158),
            bold=True,
            shadow=(32, 11, 18),
            shadow_offset=(2, 2),
        )
        pygame.draw.line(surface, GOLD_DARK, (68, 203), (342, 203), 1)
        pygame.draw.circle(surface, GOLD, (68, 203), 3)
        draw_text(
            surface,
            "Шляпы спускаются. Ты — поднимаешься.",
            15,
            (205, 203, 187),
            (68, 216),
        )
        draw_text(
            surface,
            "100 метров · ловушки · чекпоинты",
            12,
            MUTED,
            (69, 240),
            alpha=190,
        )

        for index, (label, _) in enumerate(self.LABELS):
            draw_menu_button(
                surface,
                self._rects[index],
                label,
                index,
                index == self.selected,
                self.time,
            )

        draw_text(
            surface,
            "↑ / ↓  — выбор     Enter — подтвердить",
            13,
            MUTED,
            (64, 570),
            alpha=180,
        )
        draw_text(
            surface,
            "v0.2",
            12,
            MUTED,
            (WIDTH - 40, 570),
            anchor="topright",
            alpha=150,
        )


class CatalogMenu:
    """Справочник по шляпам или по временным способностям."""

    def __init__(
        self,
        kind: str,
        config: GameConfig,
        backdrop: MenuBackdrop,
        sound: Callable[[str], None],
    ) -> None:
        self.kind = kind
        self.config = config
        self.backdrop = backdrop
        self.sound = sound
        self.time = 0.0
        self.panel = pygame.Rect(78, 30, 644, 540)
        self.back_rect = pygame.Rect(272, 504, 256, 38)

    @property
    def is_hats(self) -> bool:
        return self.kind == "hats"

    def update(self, dt: float) -> None:
        self.time += dt

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_ESCAPE,
            pygame.K_RETURN,
            pygame.K_KP_ENTER,
            pygame.K_SPACE,
            pygame.K_BACKSPACE,
        ):
            self.sound("select")
            return "back"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_rect.collidepoint(event.pos):
                self.sound("select")
                return "back"
        return None

    def draw(self, surface: pygame.Surface) -> None:
        self.backdrop.draw(surface, dim=150, kong=True)
        draw_panel(surface, self.panel)

        title = "ШЛЯПЫ" if self.is_hats else "СПОСОБНОСТИ"
        subtitle = (
            "Цвета, особые эффекты, формы и очки за разрушение"
            if self.is_hats
            else "Временные бонусы, которые появляются рядом с игроком"
        )
        draw_text(
            surface,
            title,
            31,
            GOLD,
            (self.panel.centerx, 46),
            anchor="midtop",
            bold=True,
            shadow=RED_DARK,
        )
        draw_text(
            surface,
            subtitle,
            13,
            MUTED,
            (self.panel.centerx, 85),
            anchor="midtop",
        )
        pygame.draw.line(
            surface,
            GOLD_DARK,
            (self.panel.left + 28, 112),
            (self.panel.right - 28, 112),
            1,
        )

        if self.is_hats:
            self._draw_hats(surface)
        else:
            self._draw_powerups(surface)

        draw_menu_button(
            surface,
            self.back_rect,
            "Назад",
            0,
            True,
            self.time,
            compact=True,
        )
        draw_text(
            surface,
            "Esc / Enter — вернуться в меню",
            12,
            MUTED,
            (self.panel.centerx, self.panel.bottom - 5),
            anchor="midbottom",
            alpha=180,
        )

    def _draw_hats(self, surface: pygame.Surface) -> None:
        card_width = (self.panel.width - 68) // 2
        left = self.panel.left + 28
        top = 124
        for index, definition in enumerate(self.config.hats):
            column = index % 2
            row = index // 2
            card = pygame.Rect(
                left + column * (card_width + 12),
                top + row * 66,
                card_width,
                60,
            )
            draw_alpha_rect(
                surface,
                card,
                (29, 40, 53),
                212,
                radius=7,
                border=1,
                border_color=(61, 77, 91),
            )
            pygame.draw.rect(
                surface, definition.body, (card.x + 2, card.y + 8, 3, card.height - 16)
            )
            draw_hat_icon(surface, definition, card.x + 16, card.centery - 14, 46, 30)
            draw_text(
                surface,
                definition.name,
                14,
                CREAM,
                (card.x + 66, card.y + 8),
                bold=True,
            )
            effect = EFFECT_NAMES.get(definition.effect, "обычная")
            draw_text(
                surface,
                f"{effect} · ×{definition.speed:.2f}",
                9,
                MUTED,
                (card.x + 67, card.y + 29),
                alpha=205,
            )
            score = self._hat_score_text(definition)
            negative = definition.effect == "death" or definition.destroy_score < 0
            draw_text(
                surface,
                score,
                15 if len(score) < 8 else 12,
                (255, 139, 129) if negative else GOLD_LIGHT,
                (card.right - 12, card.bottom - 10),
                anchor="bottomright",
                bold=True,
            )

        shapes = " · ".join(SHAPE_NAMES[shape] for shape in self.config.hat_shapes)
        draw_text(
            surface,
            f"Формы: {shapes}",
            10,
            (208, 195, 166),
            (self.panel.centerx, 459),
            anchor="midtop",
            bold=True,
            alpha=225,
        )
        draw_text(
            surface,
            f"Прыжок: +{self.config.jump_over_hat_score} · "
            f"под прыгающей: +{self.config.under_jumping_hat_score} · "
            f"урон: −{self.config.damage_penalty} · победа: +{self.config.victory_score}",
            10,
            MUTED,
            (self.panel.centerx, 478),
            anchor="midtop",
            alpha=210,
        )

    @staticmethod
    def _hat_score_text(definition: HatDefinition) -> str:
        if definition.effect == "glitch":
            low = definition.score_min
            high = definition.score_max
            return f"{low:+d}…{high:+d}"
        return f"{definition.destroy_score:+d}"

    def _draw_powerups(self, surface: pygame.Surface) -> None:
        y = 138
        card_width = self.panel.width - 56
        for definition in self.config.powerups:
            card = pygame.Rect(self.panel.left + 28, y, card_width, 58)
            draw_alpha_rect(
                surface,
                card,
                (29, 40, 53),
                212,
                radius=7,
                border=1,
                border_color=(61, 77, 91),
            )
            pygame.draw.rect(
                surface, definition.color, (card.x + 2, card.y + 9, 3, card.height - 18)
            )
            draw_powerup_icon(
                surface, definition, (card.x + 42, card.centery), 30, self.time
            )
            draw_text(
                surface,
                definition.name,
                16,
                CREAM,
                (card.x + 76, card.centery - 11),
                bold=True,
            )
            draw_text(
                surface,
                definition.description,
                11,
                MUTED,
                (card.x + 77, card.centery + 7),
            )
            duration = (
                "МГНОВЕННО"
                if definition.duration <= 0
                else f"{definition.duration:g} СЕК"
            )
            draw_text(
                surface,
                duration,
                15,
                definition.color,
                (card.right - 20, card.centery),
                anchor="midright",
                bold=True,
            )
            y += 63

        draw_text(
            surface,
            "Бонусы появляются рядом с игроком, действуют ограниченное время "
            "и мигают перед исчезновением.",
            11,
            (199, 188, 163),
            (self.panel.centerx, 465),
            anchor="midtop",
            alpha=220,
        )


class SettingsMenu:
    ROWS = (
        ("resolution", "Разрешение"),
        ("fullscreen", "Полный экран"),
        ("sound", "Звуки"),
        ("volume", "Громкость звуков"),
        ("music", "Музыка"),
        ("music_volume", "Громкость музыки"),
        ("difficulty", "Сложность"),
        ("show_fps", "Показывать FPS"),
        ("back", "Назад в меню"),
    )

    def __init__(
        self,
        settings: Settings,
        backdrop: MenuBackdrop,
        on_change: Callable[[str], None],
        sound: Callable[[str], None],
    ) -> None:
        self.settings = settings
        self.backdrop = backdrop
        self.on_change = on_change
        self.sound = sound
        self.selected = 0
        self.time = 0.0
        self.panel = pygame.Rect(100, 48, 600, 512)
        self.row_rects = [
            pygame.Rect(126, 138 + index * 38, 548, 33)
            for index in range(len(self.ROWS))
        ]

    def update(self, dt: float) -> None:
        self.time += dt

    def reset(self) -> None:
        self.selected = 0

    # ---------------------------------------------------------- value helpers
    def _value(self, key: str) -> str:
        if key == "resolution":
            width, height = self.settings.resolution_tuple
            return f"{width} × {height}"
        if key == "fullscreen":
            return "Вкл" if self.settings.fullscreen else "Выкл"
        if key == "sound":
            return "Вкл" if self.settings.sound_enabled else "Выкл"
        if key == "volume":
            return f"{round(self.settings.volume * 100)}%"
        if key == "music":
            return "Вкл" if self.settings.music_enabled else "Выкл"
        if key == "music_volume":
            return f"{round(self.settings.music_volume * 100)}%"
        if key == "difficulty":
            return str(DIFFICULTIES[self.settings.difficulty]["label"])
        if key == "show_fps":
            return "Вкл" if self.settings.show_fps else "Выкл"
        return ""

    def _toggle_boolean(self, key: str) -> None:
        if key == "fullscreen":
            self.settings.fullscreen = not self.settings.fullscreen
        elif key == "sound":
            self.settings.sound_enabled = not self.settings.sound_enabled
        elif key == "music":
            self.settings.music_enabled = not self.settings.music_enabled
        elif key == "show_fps":
            self.settings.show_fps = not self.settings.show_fps

    def _adjust(self, index: int, direction: int) -> str | None:
        key = self.ROWS[index][0]
        if key == "back":
            self.sound("select")
            return "back"

        if key == "resolution":
            self.settings.cycle_resolution(direction)
        elif key in {"fullscreen", "sound", "music", "show_fps"}:
            if direction > 0 and not getattr(
                self.settings,
                {
                    "fullscreen": "fullscreen",
                    "sound": "sound_enabled",
                    "music": "music_enabled",
                    "show_fps": "show_fps",
                }[key],
            ):
                self._toggle_boolean(key)
            elif direction < 0 and getattr(
                self.settings,
                {
                    "fullscreen": "fullscreen",
                    "sound": "sound_enabled",
                    "music": "music_enabled",
                    "show_fps": "show_fps",
                }[key],
            ):
                self._toggle_boolean(key)
        elif key == "volume":
            self.settings.adjust_volume(direction)
        elif key == "music_volume":
            self.settings.adjust_music_volume(direction)
        elif key == "difficulty":
            self.settings.cycle_difficulty(direction)

        self.on_change(key)
        self.sound("select")
        return None

    def _activate(self, index: int) -> str | None:
        key = self.ROWS[index][0]
        if key == "back":
            self.sound("select")
            return "back"
        if key in {"fullscreen", "sound", "music", "show_fps"}:
            self._toggle_boolean(key)
            self.on_change(key)
            self.sound("select")
        else:
            return self._adjust(index, 1)
        return None

    def _index_at(self, pos: tuple[int, int]) -> int | None:
        for index, rect in enumerate(self.row_rects):
            if rect.collidepoint(pos):
                return index
        return None

    # ---------------------------------------------------------------- events
    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % len(self.ROWS)
                self.sound("move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % len(self.ROWS)
                self.sound("move")
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                return self._adjust(self.selected, -1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                return self._adjust(self.selected, 1)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self._activate(self.selected)
            elif event.key == pygame.K_ESCAPE:
                return "back"
        elif event.type == pygame.MOUSEMOTION:
            index = self._index_at(event.pos)
            if index is not None:
                self.selected = index
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            index = self._index_at(event.pos)
            if index is not None:
                self.selected = index
                rect = self.row_rects[index]
                key = self.ROWS[index][0]
                if key == "back":
                    return self._adjust(index, 1)
                # Клик по левой стрелке уменьшает значение, по остальной строке —
                # увеличивает/переключает.
                if event.pos[0] < rect.right - 92:
                    return self._adjust(index, -1)
                return self._adjust(index, 1)
        return None

    # ---------------------------------------------------------------- drawing
    def draw(self, surface: pygame.Surface) -> None:
        self.backdrop.draw(surface, dim=142, kong=True)
        draw_panel(surface, self.panel)

        draw_text(
            surface,
            "НАСТРОЙКИ",
            31,
            GOLD,
            (self.panel.centerx, 70),
            anchor="midtop",
            bold=True,
            shadow=RED_DARK,
        )
        draw_text(
            surface,
            "Изменения применяются сразу",
            12,
            MUTED,
            (self.panel.centerx, 107),
            anchor="midtop",
            alpha=190,
        )
        pygame.draw.line(
            surface,
            GOLD_DARK,
            (self.panel.left + 26, 126),
            (self.panel.right - 26, 126),
            1,
        )

        for index, (key, label) in enumerate(self.ROWS):
            rect = self.row_rects[index]
            selected = index == self.selected
            if selected:
                draw_alpha_rect(
                    surface,
                    rect,
                    (91, 70, 42),
                    190,
                    radius=5,
                    border=1,
                    border_color=GOLD_DARK,
                )
                pygame.draw.rect(surface, GOLD, (rect.x, rect.y + 4, 3, rect.height - 8))
            else:
                pygame.draw.line(
                    surface,
                    (39, 54, 68),
                    (rect.left, rect.bottom),
                    (rect.right, rect.bottom),
                    1,
                )

            if key == "back":
                draw_text(
                    surface,
                    "←  " + label,
                    16,
                    GOLD if selected else CREAM,
                    (rect.x + 16, rect.centery),
                    anchor="midleft",
                    bold=selected,
                )
                continue

            draw_text(
                surface,
                label,
                16,
                CREAM if selected else (195, 196, 188),
                (rect.x + 16, rect.centery),
                anchor="midleft",
                bold=selected,
            )
            value = self._value(key)
            draw_text(
                surface,
                value,
                16,
                GOLD_LIGHT if selected else (213, 194, 146),
                (rect.right - 44, rect.centery),
                anchor="midright",
                bold=True,
            )
            draw_chevron(
                surface,
                (rect.right - 16, rect.centery),
                1,
                GOLD if selected else MUTED,
                size=4,
            )

        draw_text(
            surface,
            "↑ ↓ — выбрать     ← → — изменить     Enter — переключить     Esc — назад",
            12,
            MUTED,
            (self.panel.centerx, self.panel.bottom - 23),
            anchor="midbottom",
            alpha=190,
        )


class ControlsMenu:
    ROWS = (
        ("Движение", "A / D  или  ← / →"),
        ("Лестницы", "W / S  или  ↑ / ↓"),
        ("Прыжок", "Пробел  /  X"),
        ("Пауза", "Esc  /  P"),
        ("Полный экран", "F11  /  Alt+Enter"),
    )

    def __init__(
        self,
        backdrop: MenuBackdrop,
        sound: Callable[[str], None],
        config: GameConfig | None = None,
    ) -> None:
        self.backdrop = backdrop
        self.sound = sound
        self.config = config
        self.time = 0.0
        self.panel = pygame.Rect(94, 66, 612, 468)
        self.back_rect = pygame.Rect(264, 478, 272, 38)

    def update(self, dt: float) -> None:
        self.time += dt

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_ESCAPE,
            pygame.K_RETURN,
            pygame.K_KP_ENTER,
            pygame.K_SPACE,
            pygame.K_BACKSPACE,
        ):
            self.sound("select")
            return "back"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_rect.collidepoint(event.pos):
                self.sound("select")
                return "back"
        return None

    def draw(self, surface: pygame.Surface) -> None:
        self.backdrop.draw(surface, dim=142, kong=True)
        draw_panel(surface, self.panel)
        draw_text(
            surface,
            "УПРАВЛЕНИЕ",
            31,
            GOLD,
            (self.panel.centerx, 88),
            anchor="midtop",
            bold=True,
            shadow=RED_DARK,
        )
        draw_text(
            surface,
            "Поднимись на 100 метров и забери золотую шляпу",
            14,
            MUTED,
            (self.panel.centerx, 124),
            anchor="midtop",
        )
        pygame.draw.line(
            surface,
            GOLD_DARK,
            (self.panel.left + 30, 152),
            (self.panel.right - 30, 152),
            1,
        )

        y = 178
        for label, keys in self.ROWS:
            draw_text(
                surface,
                label,
                17,
                CREAM,
                (self.panel.left + 48, y),
                anchor="midleft",
                bold=True,
            )
            draw_text(
                surface,
                keys,
                16,
                GOLD,
                (self.panel.right - 48, y),
                anchor="midright",
            )
            y += 43

        # Подсказка-цель.
        goal_rect = pygame.Rect(
            self.panel.left + 42, 386, self.panel.width - 84, 82
        )
        draw_alpha_rect(
            surface,
            goal_rect,
            (84, 60, 34),
            150,
            radius=6,
            border=1,
            border_color=GOLD_DARK,
        )
        draw_golden_hat(surface, goal_rect.x + 38, goal_rect.y + 29, 0.72)
        draw_text(
            surface,
            "ЦЕЛЬ: золотая шляпа на самом верху башни.",
            14,
            GOLD_LIGHT,
            (goal_rect.x + 72, goal_rect.y + 10),
            bold=True,
        )
        jump_score = self.config.jump_over_hat_score if self.config else 100
        draw_text(
            surface,
            f"Прыжок над шляпой: +{jump_score}. Чекпоинты сохраняют прогресс.",
            12,
            (202, 196, 181),
            (goal_rect.x + 72, goal_rect.y + 34),
        )
        damage = self.config.damage_penalty if self.config else 1000
        draw_text(
            surface,
            f"Шипы, лужи, цепи и огонь опасны. Урон отнимает жизнь и {damage} очков.",
            12,
            (202, 196, 181),
            (goal_rect.x + 72, goal_rect.y + 54),
        )

        draw_menu_button(
            surface,
            self.back_rect,
            "Назад",
            0,
            True,
            self.time,
            compact=True,
        )


class PauseMenu:
    LABELS = (
        ("Продолжить", "resume"),
        ("Начать заново", "restart"),
        ("Главное меню", "menu"),
        ("Выход", "quit"),
    )

    def __init__(self, sound: Callable[[str], None]) -> None:
        self.sound = sound
        self.time = 0.0
        self.selected = 0
        self.panel = pygame.Rect(250, 142, 300, 334)
        self.rects = [
            pygame.Rect(274, 235 + index * 50, 252, 39)
            for index in range(len(self.LABELS))
        ]

    def update(self, dt: float) -> None:
        self.time += dt

    def reset(self) -> None:
        self.selected = 0

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % len(self.LABELS)
                self.sound("move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % len(self.LABELS)
                self.sound("move")
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.sound("select")
                return self.LABELS[self.selected][1]
            elif event.key == pygame.K_ESCAPE:
                self.sound("select")
                return "resume"
        elif event.type == pygame.MOUSEMOTION:
            for index, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos):
                    self.selected = index
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos):
                    self.selected = index
                    self.sound("select")
                    return self.LABELS[index][1]
        return None

    def draw(self, surface: pygame.Surface) -> None:
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((2, 6, 11, 178))
        surface.blit(veil, (0, 0))
        draw_panel(surface, self.panel)
        draw_text(
            surface,
            "ПАУЗА",
            34,
            GOLD,
            (self.panel.centerx, 160),
            anchor="midtop",
            bold=True,
            shadow=RED_DARK,
        )
        draw_text(
            surface,
            "Шляпы тоже ждут",
            13,
            MUTED,
            (self.panel.centerx, 202),
            anchor="midtop",
            alpha=190,
        )
        for index, (label, _) in enumerate(self.LABELS):
            draw_menu_button(
                surface,
                self.rects[index],
                label,
                index,
                index == self.selected,
                self.time,
                compact=True,
            )
        draw_text(
            surface,
            "Esc — продолжить",
            12,
            MUTED,
            (self.panel.centerx, self.panel.bottom - 18),
            anchor="midbottom",
            alpha=170,
        )


class EndMenu:
    def __init__(
        self,
        won: bool,
        score: int,
        elapsed: float,
        difficulty: str,
        sound: Callable[[str], None],
        *,
        destroyed: int = 0,
        jumped: int = 0,
        lives: int = 0,
        damage: int = 0,
    ) -> None:
        self.won = won
        self.score = score
        self.elapsed = elapsed
        self.difficulty = difficulty
        self.sound = sound
        self.destroyed = destroyed
        self.jumped = jumped
        self.lives = lives
        self.damage = damage
        self.time = 0.0
        self.selected = 0
        self.LABELS = (
            ("Играть снова", "restart"),
            ("Главное меню", "menu"),
            ("Выход", "quit"),
        )
        self.panel = pygame.Rect(170, 74, 460, 450)
        self.rects = [
            pygame.Rect(216, 356 + index * 48, 368, 40)
            for index in range(len(self.LABELS))
        ]

    def update(self, dt: float) -> None:
        self.time += dt

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % len(self.LABELS)
                self.sound("move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % len(self.LABELS)
                self.sound("move")
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.sound("select")
                return self.LABELS[self.selected][1]
            elif event.key == pygame.K_ESCAPE:
                self.sound("select")
                return "menu"
        elif event.type == pygame.MOUSEMOTION:
            for index, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos):
                    self.selected = index
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos):
                    self.selected = index
                    self.sound("select")
                    return self.LABELS[index][1]
        return None

    def draw(self, surface: pygame.Surface) -> None:
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((2, 6, 11, 196))
        surface.blit(veil, (0, 0))

        if self.won:
            # Золотые лучи победы, медленно вращающиеся за панелью.
            rays = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            for index in range(18):
                angle = self.time * 0.18 + index * (math.tau / 18)
                inner = 210
                outer = 420
                start = (
                    self.panel.centerx + math.cos(angle) * inner,
                    self.panel.centery + math.sin(angle) * inner,
                )
                end = (
                    self.panel.centerx + math.cos(angle) * outer,
                    self.panel.centery + math.sin(angle) * outer,
                )
                pygame.draw.line(rays, (*GOLD, 18), start, end, 18)
            surface.blit(rays, (0, 0))

        draw_panel(surface, self.panel, alpha=248)
        title = "ПОБЕДА!" if self.won else "ИГРА ОКОНЧЕНА"
        title_color = GOLD if self.won else RED
        draw_text(
            surface,
            title,
            41,
            title_color,
            (self.panel.centerx, 94),
            anchor="midtop",
            bold=True,
            shadow=(37, 13, 18) if self.won else (54, 12, 18),
            shadow_offset=(3, 3),
        )

        if self.won:
            glow = pygame.Surface((180, 110), pygame.SRCALPHA)
            pulse = 0.5 + 0.5 * math.sin(self.time * 3.0)
            pygame.draw.ellipse(
                glow,
                (*GOLD, int(22 + pulse * 12)),
                glow.get_rect(),
            )
            surface.blit(glow, (self.panel.centerx - 90, 125))
            draw_golden_hat(surface, self.panel.centerx, 178, 1.25)
        else:
            pygame.draw.circle(
                surface, (64, 25, 31), (self.panel.centerx, 172), 35
            )
            pygame.draw.circle(
                surface, RED_DARK, (self.panel.centerx, 172), 34, 2
            )
            draw_text(
                surface,
                "KONG",
                18,
                RED,
                (self.panel.centerx, 172),
                anchor="center",
                bold=True,
            )

        subtitle = (
            "Золотая шляпа твоя. Kong в ярости."
            if self.won
            else "Kong смеётся. Башня осталась непокорённой."
        )
        draw_text(
            surface,
            subtitle,
            14,
            CREAM if self.won else (213, 180, 176),
            (self.panel.centerx, 214),
            anchor="midtop",
        )

        draw_text(
            surface,
            "ИТОГОВЫЙ СЧЁТ",
            9,
            MUTED,
            (self.panel.centerx, 244),
            anchor="midtop",
            bold=True,
            alpha=190,
        )
        score_color = (
            RED if self.score < 0 else (GOLD_LIGHT if self.won else CREAM)
        )
        draw_text(
            surface,
            f"{self.score:,}".replace(",", " "),
            31,
            score_color,
            (self.panel.centerx, 257),
            anchor="midtop",
            bold=True,
        )

        pygame.draw.line(
            surface,
            GOLD_DARK,
            (self.panel.left + 38, 304),
            (self.panel.right - 38, 304),
            1,
        )
        draw_text(
            surface,
            f"Разрушено шляп: {self.destroyed}   ·   Перепрыгнуто: {self.jumped}",
            12,
            (200, 195, 178),
            (self.panel.centerx, 315),
            anchor="midtop",
        )
        draw_text(
            surface,
            f"Время: {self._format_time(self.elapsed)}   ·   "
            f"Жизней: {max(0, self.lives)}   ·   "
            f"Урон: {self.damage}   ·   "
            f"Сложность: {DIFFICULTIES[self.difficulty]['label']}",
            12,
            MUTED,
            (self.panel.centerx, 333),
            anchor="midtop",
        )
        for index, (label, _) in enumerate(self.LABELS):
            draw_menu_button(
                surface,
                self.rects[index],
                label,
                index,
                index == self.selected,
                self.time,
                compact=True,
            )

    @staticmethod
    def _format_time(seconds: float) -> str:
        minutes = int(seconds) // 60
        rest = int(seconds) % 60
        return f"{minutes:02d}:{rest:02d}"


_EFFECT_LABELS = {
    "hammer": "МОЛОТОК",
    "steel_boots": "САПОГИ",
    "speed": "УСКОРЕНИЕ",
    "steel_skin": "СТАЛЬНАЯ КОЖА",
}


class HUD:
    def __init__(self, config: GameConfig) -> None:
        self.config = config
        self.mini_hat = pygame.transform.scale(hat_sprite(config.hats[0]), (23, 15))

    def draw(self, surface: pygame.Surface, game: "Game") -> None:
        bar = pygame.Surface((WIDTH, 47), pygame.SRCALPHA)
        bar.fill((5, 10, 18, 226))
        surface.blit(bar, (0, 0))
        pygame.draw.line(surface, GOLD_DARK, (0, 46), (WIDTH, 46), 1)
        pygame.draw.line(surface, (46, 59, 71), (0, 44), (WIDTH, 44), 1)

        draw_text(surface, "ЖИЗНИ", 10, MUTED, (16, 6), bold=True, alpha=190)
        for index in range(max(0, min(9, game.lives))):
            surface.blit(self.mini_hat, (16 + index * 25, 23))

        draw_text(
            surface,
            "СЧЁТ",
            10,
            MUTED,
            (WIDTH // 2, 6),
            anchor="midtop",
            bold=True,
            alpha=190,
        )
        draw_text(
            surface,
            f"{game.score:06d}",
            19,
            RED if game.score < 0 else GOLD_LIGHT,
            (WIDTH // 2, 20),
            anchor="midtop",
            bold=True,
        )

        altitude = int(round(game.level.altitude(game.player.y)))
        draw_text(
            surface,
            "ВЫСОТА",
            10,
            MUTED,
            (662, 6),
            anchor="midtop",
            bold=True,
            alpha=190,
        )
        draw_text(
            surface,
            f"{altitude:03d} / 100 м",
            16,
            (192, 219, 199),
            (662, 20),
            anchor="midtop",
            bold=True,
        )

        draw_text(
            surface,
            "ВРЕМЯ",
            10,
            MUTED,
            (WIDTH - 16, 6),
            anchor="topright",
            bold=True,
            alpha=190,
        )
        minutes = int(game.elapsed) // 60
        seconds = int(game.elapsed) % 60
        draw_text(
            surface,
            f"{minutes:02d}:{seconds:02d}",
            19,
            CREAM,
            (WIDTH - 16, 20),
            anchor="topright",
            bold=True,
        )

        self._draw_effects(surface, game)

        # Короткая цель в начале раунда.
        if game.elapsed < 9.0 and game.state == "playing":
            fade = min(1.0, (9.0 - game.elapsed) / 1.5)
            hint = (
                "Цель: поднимись на 100 метров к золотой шляпе. "
                f"Осторожно: ловушки и урон −{self.config.damage_penalty}."
            )
            draw_text(
                surface,
                hint,
                12,
                (232, 218, 186),
                (WIDTH // 2, HEIGHT - 22),
                anchor="midbottom",
                alpha=int(205 * fade),
            )
        elif game.state == "playing":
            draw_text(
                surface,
                "Esc / P — пауза",
                12,
                MUTED,
                (WIDTH // 2, HEIGHT - 18),
                anchor="midbottom",
                alpha=120,
            )

    def _draw_effects(self, surface: pygame.Surface, game: "Game") -> None:
        active = [
            definition
            for definition in self.config.powerups
            if definition.key in game.effects
        ]
        if not active:
            return

        for index, definition in enumerate(active):
            x = 16 + index * 156
            y = 55
            rect = pygame.Rect(x, y, 148, 28)
            draw_alpha_rect(
                surface,
                rect,
                (14, 23, 34),
                214,
                radius=6,
                border=1,
                border_color=definition.color,
            )
            draw_powerup_icon(
                surface,
                definition,
                (rect.x + 17, rect.centery),
                19,
                game.elapsed,
            )
            draw_text(
                surface,
                _EFFECT_LABELS.get(definition.key, definition.name.upper()),
                9,
                (213, 221, 226),
                (rect.x + 32, rect.y + 4),
                bold=True,
            )
            remaining = game.effects[definition.key]
            draw_text(
                surface,
                f"{max(0.0, remaining):.0f} с",
                11,
                definition.color,
                (rect.right - 8, rect.bottom - 5),
                anchor="bottomright",
                bold=True,
            )
            if definition.duration > 0:
                ratio = max(0.0, min(1.0, remaining / definition.duration))
                track = pygame.Rect(rect.x + 5, rect.bottom - 4, rect.width - 10, 2)
                pygame.draw.rect(surface, (43, 54, 65), track)
                pygame.draw.rect(
                    surface,
                    definition.color,
                    (track.x, track.y, int(track.width * ratio), track.height),
                )
