import os
import unittest
from unittest.mock import Mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from game_config import load_game_config
from gui import MainMenu, MenuBackdrop


class DanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))
        cls.backdrop = MenuBackdrop(load_game_config())

    def setUp(self):
        self.menu = MainMenu(self.backdrop, Mock())
        self.menu.selected = 2

    def press(self, keys):
        for name in keys.split():
            action = self.menu.handle_event(pygame.event.Event(
                pygame.KEYDOWN, key=pygame.key.key_code(name)))
            self.assertIsNone(action)

    def test_code_and_exit(self):
        self.press("up up down down left right left right b a")
        self.assertIsNotNone(self.menu.dance)
        self.press("return down")
        surface = pygame.Surface((800, 600))
        self.menu.draw(surface)
        first = pygame.image.tobytes(surface, "RGB")
        self.menu.update(0.25)
        self.menu.draw(surface)
        self.assertNotEqual(first, pygame.image.tobytes(surface, "RGB"))
        self.press("escape")
        self.assertIsNone(self.menu.dance)
        self.assertEqual(self.menu.selected, 2)

    def test_typo_and_retry(self):
        self.press("up up down down left right left right a b")
        self.assertIsNone(self.menu.dance)
        self.press("up up down down left right left right b a")
        self.menu.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))
        self.assertIsNone(self.menu.dance)
