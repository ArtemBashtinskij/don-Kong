import unittest
from collections import defaultdict
from types import SimpleNamespace

import pygame
from level import Beam
from player import Player


class PhysicsTests(unittest.TestCase):
    def setUp(self):
        self.level = SimpleNamespace(beams=[Beam(100, 200, 100)], ground_y=500)
        self.keys = defaultdict(bool)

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
