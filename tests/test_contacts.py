import unittest
from types import SimpleNamespace

from game_config import load_game_config
from hats import HatManager
from level import Beam
from settings import Settings


class Contacts(unittest.TestCase):
    def setUp(self):
        beam = Beam(0, 800, 230, slant=6)
        self.manager = HatManager(SimpleNamespace(top_beam=beam), Settings(), load_game_config())
        self.manager.spawn_enabled = False
        self.left = self.manager.spawn(200, 230, shape="normal")
        self.right = self.manager.spawn(236, 230, shape="normal")
        self.left.direction, self.right.direction = 1, -1

    def test_head_on(self):
        self.manager.update(1/60)
        self.assertEqual((self.left.direction, self.right.direction), (-1, 1))
        self.assertFalse(self.left.hitbox.colliderect(self.right.hitbox))
        self.assertIn(("bounce", self.left), self.manager.events)
        self.manager.update(1/60)
        self.assertEqual(self.manager.events, [])

    def test_overtake(self):
        self.right.direction = 1
        self.left.speed, self.right.speed = 120, 80
        self.manager.update(1/60)
        self.assertEqual((self.left.speed, self.right.speed), (80, 120))

    def test_separating(self):
        self.left.direction, self.right.direction = -1, 1
        self.manager._resolve_contacts()
        self.assertFalse(self.manager.events)
        self.assertFalse(self.left.hitbox.colliderect(self.right.hitbox))

    def test_jump_clearance(self):
        self.left.lift = 24
        self.manager._resolve_contacts()
        self.assertEqual(self.left.direction, 1)

    def test_different_beams(self):
        self.right.beam = Beam(0, 800, 240)
        self.manager._resolve_contacts()
        self.assertEqual(self.right.direction, -1)

    def test_falling_pair(self):
        self.left.state = self.right.state = "falling"
        self.left.vx, self.right.vx = 21, -25
        self.manager._resolve_contacts()
        self.assertEqual((self.left.vx, self.right.vx), (-25, 21))
