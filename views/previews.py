"""Изолированные образцы для просмотра игровых анимаций."""
import math
import random
from contextlib import contextmanager
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Callable

import pygame

from checkpoint_cat import draw_goal_cat
from game import Game
from gui import CatalogMenu, ControlsMenu, EndMenu, MainMenu, MenuBackdrop, PauseMenu, SettingsMenu
from hats import Hat, SHAPE_NAMES
from hazards import ChainBall, FireTrail, FlameVent, SlimeTrail, SlowPuddle, Spikes
from kong import Kong
from level import Beam
from player import Player
from powerups import Powerup
from settings import Settings
from simulation import SilentAudio
from views.dance import Dance
from views.powerups import draw_hammer_player, draw_steel_boots, draw_steel_skin
from views.skyline import title_screen


@dataclass(frozen=True)
class Clip:
    name: str
    seconds: float
    render: Callable[[pygame.Surface, float], str | None]
    scene: bool = False


@contextmanager
def isolated_random():
    # Конструктор шляпы использует глобальный генератор.
    state = random.getstate()
    try:
        random.seed(101)
        yield
    finally:
        random.setstate(state)


def hero(pose):
    def draw(surface, t):
        p = Player(100, 103)
        p.time = t
        p.on_ground = True
        if pose == "walk":
            p.walk_phase = t * math.tau * 2 + 1e-8
        elif pose == "jump":
            p.on_ground = False
            p.y -= 160 * t * (1 - t)
            p.vy = 320 * t - 160
        elif pose in ("climb", "exit", "down"):
            p.climbing = True
            p.climb_phase = t * math.pi * 3
            if pose != "climb":
                p.ladder = SimpleNamespace(top=85)
                p.y = 85 + (29.99 - 30*t if pose == "exit" else 30*t)
        elif pose == "shield":
            p.invulnerable = 1
        p.draw(surface)
        if pose == "hammer":
            draw_hammer_player(surface, p.x, p.y, 1, min(1, t / .22), t)
        elif pose == "boots":
            draw_steel_boots(surface, p.rect, 0, t)
        elif pose == "skin":
            draw_steel_skin(surface, p.rect, 0, t)
        elif pose == "stun":
            Game.draw_stun(surface, p, 0, t)
        name, frame = p._animation_frame()
        return f"{name}  /  {frame:02d}"
    return draw


def boss_clip(name, state):
    boss = Kong(100, 136)
    boss.state = state

    def draw(surface, t):
        boss.state_time = boss.idle_time = t
        boss.draw(surface)
        return boss._current_frame()

    return Clip(name, sum(dt for _, dt in boss._sequence()), draw)


def hat_clip(definition):
    hats = [Hat(0, 100, 100, Beam(0, 200, 100), 1, 100, definition, shape)
            for shape in SHAPE_NAMES]
    falling = Hat(1, 100, 100, hats[0].beam, 1, 100, definition)
    falling.state = "falling"
    hats.append(falling)

    def draw(surface, t):
        hat = hats[int(t)]
        hat.time = t
        if hat is falling:
            hat.rotation = 360 * t
            hat.y = 38 + 110 * (t % 1) ** 2
        elif hat.shape == "jumping":
            hat.lift = 42 * abs(math.sin(math.pi * t))
        hat.draw(surface, 0)
        return "Падение" if hat is falling else SHAPE_NAMES[hat.shape]

    return Clip(definition.name, len(hats), draw)


def object_clip(name, obj, duration=4):
    def draw(surface, t):
        if hasattr(obj, "age"):
            obj.age = t
        obj.draw(surface, 0, t)
    return Clip(name, duration, draw)


class World:
    """Проигрываем физику с постоянным шагом, при перемотке пересчитываем с начала."""

    def __init__(self, config):
        self.game = Game(Settings(), SilentAudio(), config)
        self.last = None
        self.tick = 0

    def render(self, kind):
        def draw(surface, t):
            game = self.game
            target = round(t * 60)
            if self.last != kind or target < self.tick:
                self.last, self.tick = kind, 0
                game.hats.rng.seed(303)
                game.rng.seed(101)
                game.start_new_game()
                if kind == "dust":
                    game._add_dust(100, 96, 14)
                elif kind == "stars":
                    game._add_stars(100, 90)
                elif kind == "confetti":
                    for _ in range(24):
                        game._add_confetti(100, 94)
                elif kind == "points":
                    game._add_text(100, 100, "+100", (255, 215, 120))
            while self.tick < target:
                if kind == "intro":
                    game._update_intro(1/60)
                else:
                    game._update_particles(1/60)
                    game._update_texts(1/60)
                self.tick += 1
            if kind == "intro":
                game.draw(surface)
            elif kind in ("hit", "goal", "pause"):
                game.state = "playing"
                game.hit_flash = max(0, .4-t) if kind == "hit" else 0
                game.goal_flash = max(0, .7-t) if kind == "goal" else 0
                game.draw(surface)
            else:
                for obj in game.particles + game.texts:
                    obj.draw(surface, 0)
        return draw

    def rose(self, active, current):
        def draw(surface, t):
            self.game.level._draw_checkpoint(
                surface, SimpleNamespace(x=100, y=105), 0, active, current, t)
        return draw


def catalog(config):
    world = World(config)
    bg = MenuBackdrop(config)
    audio = SilentAudio()

    def scene(view):
        def draw(surface, t):
            bg.time = view.time = t
            view.draw(surface)
        return draw

    pause = PauseMenu(audio.play)
    pause_background = world.render("pause")

    def paused(surface, t):
        pause_background(surface, 0)
        pause.time = t
        pause.draw(surface)

    camera = config.camera
    return {
        "Герой": [Clip(name, duration, hero(pose)) for name, duration, pose in (
            ("Ходьба", 1, "walk"), ("Покой", 2, "idle"), ("Прыжок", 1, "jump"),
            ("Лестница", 1, "climb"), ("Выход с лестницы", 1, "exit"),
            ("Спуск", 1, "down"), ("Удар молотком", .8, "hammer"),
            ("Стальные сапоги", 2, "boots"), ("Стальная кожа", 2, "skin"),
            ("Неуязвимость", 1, "shield"), ("Оглушение", 2, "stun"))],
        "Босс": [boss_clip("Покой", "idle"), boss_clip("Бросок", "throw"),
                 boss_clip("Злость", "angry"), boss_clip("Смех", "laugh")],
        "Шляпы": [hat_clip(d) for d in config.hats],
        "Бонусы": [object_clip(d.name, Powerup(d, 100, 104, 4, 0)) for d in config.powerups],
        "Ловушки": [
            object_clip("Шипы", Spikes(100, 90, 90)),
            object_clip("Лужа", SlowPuddle(100, 90, 90, 0)),
            object_clip("Маятник", ChainBall(100, 25, 95, .85, math.pi, 0), 2),
            object_clip("Огненная ловушка", FlameVent(100, 120, 0), 3.6),
            object_clip("Огненный след", FireTrail(100, 100, 2, 0), 2),
            object_clip("Слизь", SlimeTrail(100, 95, 2, 0), 2)],
        "Эффекты": [
            Clip("Кошка Вито Корлеоне", 3, lambda s, t: draw_goal_cat(s, 100, 100, t)),
            Clip("Бутон", 2, world.rose(False, False)),
            Clip("Роза", 2, world.rose(True, False)),
            Clip("Текущая роза", 3, world.rose(True, True)),
            Clip("Пыль", .7, world.render("dust")),
            Clip("Искры", .7, world.render("stars")),
            Clip("Конфетти", .7, world.render("confetti")),
            Clip("Очки", 1.1, world.render("points")),
            Clip("Урон", 1, world.render("hit"), True),
            Clip("Спасение", 1, world.render("goal"), True)],
        "Сцены": [
            Clip("Заставка", 8, title_screen, True),
            Clip("Главное меню", 10, scene(MainMenu(bg, audio.play)), True),
            Clip("Вступление", camera.intro_hold + camera.intro_descent, world.render("intro"), True),
            Clip("Лунная походка", 12, scene(Dance(bg)), True),
            Clip("Настройки", 6, scene(SettingsMenu(Settings(), bg, lambda key: None, audio.play)), True),
            Clip("Управление", 6, scene(ControlsMenu(bg, audio.play, config)), True),
            Clip("Каталог шляп", 6, scene(CatalogMenu("hats", config, bg, audio.play)), True),
            Clip("Способности", 6, scene(CatalogMenu("powerups", config, bg, audio.play)), True),
            Clip("Пауза", 6, paused, True),
            Clip("Победа", 6, scene(EndMenu(True, 1200, 88, audio.play)), True),
            Clip("Поражение", 6, scene(EndMenu(False, 350, 45, audio.play)), True)]
    }
