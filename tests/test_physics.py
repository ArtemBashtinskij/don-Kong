import unittest
from collections import defaultdict
from types import SimpleNamespace

import pygame
from level import Beam, Ladder
from player import Player


class PhysicsTests(unittest.TestCase):
    def setUp(self):
        self.level = SimpleNamespace(beams=[Beam(100, 200, 100)], ground_y=500)
        self.keys = defaultdict(bool)

    def test_grab_ladder_during_jump(self):
        self.level.ladders = [Ladder(150, -40, 100)]
        for key, velocity in ((pygame.K_UP, -200), (pygame.K_w, 200)):
            with self.subTest(key=key):
                player = Player(164, 50)
                player.on_ground = False
                player.jumping = True
                player.vy = velocity
                keys = defaultdict(bool, {key: True})
                player.update(1 / 60, self.level, keys)
                self.assertTrue(player.climbing)
                self.assertFalse(player.jumping)
                self.assertEqual((player.x, player.vy), (150, 0))
                self.assertLess(player.y, 50)
                player.update(1 / 60, self.level, keys, True)
                player.update(1 / 60, self.level, keys)
                self.assertFalse(player.climbing)
                player.update(1 / 60, self.level, self.keys)
                player.update(1 / 60, self.level, keys)
                self.assertTrue(player.climbing)

    def test_jump_past_ladder(self):
        self.level.ladders = [Ladder(150, -40, 100)]
        for x, y, up in ((150, 50, False), (185, 50, True), (150, -60, True)):
            player = Player(x, y)
            player.on_ground = False
            player.jumping = True
            self.keys[pygame.K_UP] = up
            player.update(1 / 60, self.level, self.keys)
            self.assertFalse(player.climbing)

    def test_both_beam_edges(self):
        for start, key, expected in [(88, pygame.K_d, 89), (212, pygame.K_a, 211)]:
            with self.subTest(start=start):
                player = Player(start, 110)
                player.update(1 / 60, self.level, defaultdict(bool, {key: True}))
                self.assertEqual(player.x, expected)

    def test_jump_once(self):
        player = Player(150, 100)
        player.on_ground = True
        self.assertIn("jump", player.update(0.01, self.level, self.keys, True))
        self.assertNotIn("jump", player.update(0.01, self.level, self.keys, True))

    def test_stop_resets_stride(self):
        player = Player(150, 100)
        player.walk_phase = 1
        player.update(0.01, self.level, self.keys)
        self.assertEqual(player.walk_phase, 0)
