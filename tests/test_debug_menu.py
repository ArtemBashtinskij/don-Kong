import os
import random
import unittest
from unittest.mock import Mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from app import App
from settings import Settings


def key(code):
    return pygame.event.Event(pygame.KEYDOWN, key=code)


def click(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


class DebugTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((800, 600))

    def setUp(self):
        self.app = App(Mock(), Settings(), Mock())

    def test_game_is_frozen_and_input_is_consumed(self):
        self.app.start_game()
        game = self.app.game
        game.state = "playing"
        state = random.getstate()
        self.app.audio.reset_mock()
        self.app.handle_event(key(pygame.K_F3))
        self.app.handle_event(key(pygame.K_SPACE))
        self.app.update(.4)
        self.app.draw(self.screen)
        self.app.handle_event(key(pygame.K_ESCAPE))
        self.assertIsNone(self.app.debug_menu)
        self.assertIs(game, self.app.game)
        self.assertEqual(game.elapsed, 0)
        self.assertFalse(game.jump_requested)
        self.assertFalse(self.app.paused)
        self.assertEqual(self.app.audio.mock_calls, [])
        self.assertEqual(random.getstate(), state)

    def test_click_seek_speed_and_step(self):
        self.app.mode = "menu"
        self.app.handle_event(click(self.app.main_menu.DEBUG_BUTTON.center))
        menu = self.app.debug_menu
        self.app.handle_event(click(menu.TRACK.center))
        self.app.update(.2)
        self.assertEqual(menu.time, menu.clip.seconds / 2)
        menu.press(pygame.K_PERIOD)
        self.assertAlmostEqual(menu.time, .5 + 1/60)
        menu.press(pygame.K_COMMA)
        menu.press(pygame.K_MINUS)
        menu.press(pygame.K_SPACE)
        menu.update(.2)
        self.assertAlmostEqual(menu.time, .6)
        menu.press(pygame.K_LEFT)
        self.assertEqual(menu.names[menu.group], "Сцены")
        self.assertEqual(menu.time, 0)
        self.app.handle_event(key(pygame.K_F3))
        self.assertIsNone(self.app.debug_menu)
        self.assertEqual(self.app.mode, "menu")

    def test_all_clips_render_and_rewind(self):
        self.app.handle_event(key(pygame.K_F3))
        menu = self.app.debug_menu
        self.assertEqual(len(menu.groups["Шляпы"]), len(self.app.config.hats))
        self.assertEqual(len(menu.groups["Бонусы"]), len(self.app.config.powerups))
        self.assertIn("Лунная походка", [c.name for c in menu.groups["Сцены"]])
        for group, clips in enumerate(menu.groups.values()):
            for index, clip in enumerate(clips):
                with self.subTest(clip=clip.name):
                    menu.select(group, index)
                    menu.update(.1)
                    menu.draw(self.screen)
                    before = pygame.image.tobytes(self.screen, "RGB")
                    menu.update(clip.seconds * .8)
                    menu.draw(self.screen)
                    menu.press(pygame.K_r)
                    menu.update(.1)
                    menu.draw(self.screen)
                    self.assertEqual(before, pygame.image.tobytes(self.screen, "RGB"),
                                     msg=clip.name)

    def test_all_hero_frames_and_mirror(self):
        self.app.handle_event(key(pygame.K_F3))
        menu = self.app.debug_menu
        frames = set()
        for clip in menu.groups["Герой"]:
            for tick in range(60):
                detail = clip.render(menu.sprite, tick / 60)
                frames.add(int(detail.split("/")[-1]))
        self.assertEqual(frames, set(range(1, 13)))
        menu.draw(self.screen)
        crop = self.screen.subsurface((450, 214, 180, 168))
        expected = pygame.transform.flip(crop, True, False)
        menu.press(pygame.K_m)
        menu.draw(self.screen)
        self.assertEqual(pygame.image.tobytes(crop, "RGB"),
                         pygame.image.tobytes(expected, "RGB"), msg="mirror")
