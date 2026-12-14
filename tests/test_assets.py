"""Test pure utility functions without opening the game window."""

import unittest
from assets import clamp


class AssetsTests(unittest.TestCase):
    def test_clamp_inside_range(self):
        self.assertEqual(clamp(3, 0, 5), 3)

    def test_clamp_below_range(self):
        self.assertEqual(clamp(-4, 0, 5), 0)

    def test_clamp_above_range(self):
        self.assertEqual(clamp(19, 0, 5), 5)


if __name__ == "__main__":
    unittest.main()
