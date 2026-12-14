import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from checkpoint_cat import draw_cat
from game_config import load_game_config
from level import Level
from player import Player


class MovementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))

    @patch("views.player.custom_sprite", return_value=None)
    def test_jump_frames(self, _sprite):
        player = Player(40, 60)
        player.on_ground = False
        frames = []
        for player.vy in (-100, 100):
            frame = pygame.Surface((80, 80))
            player.draw(frame)
            frames.append(pygame.image.tobytes(frame, "RGB"))
        self.assertNotEqual(*frames)

    @patch("checkpoint_cat.custom_sprite", return_value=None)
    def test_cat_animation(self, _sprite):
        frames = []
        for time in (0, 0.5):
            frame = pygame.Surface((64, 64), pygame.SRCALPHA)
            draw_cat(frame, 32, 45, time)
            self.assertGreater(pygame.mask.from_surface(frame).count(), 100)
            frames.append(pygame.image.tobytes(frame, "RGBA"))
        self.assertNotEqual(*frames)

    @patch("views.level.draw_cat")
    def test_cat_follows_checkpoint(self, cat):
        level = Level(load_game_config())
        for point in level.checkpoint_list:
            cat.reset_mock()
            level.draw(pygame.display.get_surface(), 1, point.y - 300, point.index)
            cat.assert_called_once()
            self.assertAlmostEqual(cat.call_args.args[2], 300, delta=10)
