from dataclasses import replace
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

    def test_summit_approach_faces_incoming_hats(self):
        config = load_game_config()
        for seed in (0, 1, 17, 42, 57, 73, 999):
            with self.subTest(seed=seed):
                level = Level(replace(config, tower=replace(config.tower, seed=seed)))
                ladder = level.ladders[0]
                top = level.top_beam
                self.assertLess(ladder.x, top.center_x)
                self.assertGreater(level.kong_x, top.center_x)
                self.assertLess(ladder.x + 100, level.goal_rect.left)
                self.assertLess(level.goal_rect.right, level.hat_spawn[0])
                self.assertEqual(top.hat_direction, -1)
                self.assertGreater(abs(ladder.x - level.ladders[1].x), 60)
                self.assertEqual(ladder.top, top.y_at(ladder.x))
                self.assertEqual(ladder.bottom, level.beams[1].y_at(ladder.x))

    @patch("views.level.draw_goal_cat")
    def test_cat_only_at_summit(self, cat):
        level = Level(load_game_config())
        screen = pygame.display.get_surface()
        level.draw(screen, 1, level.max_camera)
        cat.assert_not_called()
        level.draw(screen, 1, 0)
        cat.assert_called_once()
        self.assertTrue(level.goal_rect.collidepoint(*cat.call_args.args[1:3]))

    def test_rose_changes_after_activation(self):
        level = Level(load_game_config())
        point = level.checkpoint_list[1]
        images = set()
        for active, current in ((False, False), (True, False), (True, True)):
            frame = pygame.Surface((800, 100))
            level._draw_checkpoint(frame, point, point.y-70, active, current, 1)
            images.add(pygame.image.tobytes(frame, "RGB"))
        self.assertEqual(len(images), 3)
