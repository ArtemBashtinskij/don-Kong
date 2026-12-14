import os
import unittest
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from assets import pixel_sprite
from player import Player
from views.powerups import draw_hammer_player


class SpriteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))

    def test_palette_background(self):
        names = [f"Carleone/Carleone{i}.png" for i in range(1, 13)]
        names.extend(["Cat/Cat.png", "Hammer/Hammer.png", "Hammer/Hammer_swing.png"])
        for name in names:
            with self.subTest(name=name):
                mask = pygame.mask.from_surface(pixel_sprite(name, 40))
                self.assertFalse(mask.get_at((0, 0)))
                self.assertGreater(mask.count(), 0)

    def test_ladder_exit(self):
        player = Player(40, 100)
        player.climbing = True
        player.ladder = SimpleNamespace(top=50)
        frames = []
        for distance in (29, 23, 17, 11, 5):
            player.y = player.ladder.top + distance
            frames.append(player._animation_frame()[1])
        self.assertEqual(frames, [8, 9, 10, 11, 12])

    def test_hammer_swing(self):
        for facing in (-1, 1):
            poses = []
            for progress in (0, 0.4):
                surface = pygame.Surface((128, 100), pygame.SRCALPHA)
                draw_hammer_player(surface, 64, 90, facing, progress, 0)
                poses.append(surface.get_bounding_rect())
            self.assertLess(poses[0].top, poses[1].top)
            self.assertGreater(facing * (poses[1].centerx - 64), 0)

    def test_all_player_frames_face_both_ways(self):
        from unittest.mock import patch

        player = Player(48, 70)
        player.invulnerable = 0
        with patch("views.player.custom_sprite", return_value=None):
            for frame in range(1, 13):
                player.climbing = frame >= 6
                with self.subTest(frame=frame), patch.object(
                    player, "_animation_frame", return_value=("climb" if player.climbing else "walk", frame)
                ):
                    original = pixel_sprite(f"Carleone/Carleone{frame}.png", 40)
                    for facing in (1, -1):
                        player.facing = facing
                        screen = pygame.Surface((96, 96), pygame.SRCALPHA)
                        player.draw(screen)
                        expected = original if facing == 1 else pygame.transform.flip(original, True, False)
                        # Сравниваем кадр выше тени под ногами.
                        reference = pygame.Surface((40, 37), pygame.SRCALPHA)
                        reference.blit(expected, (0, 0))
                        actual = screen.subsurface((28, 30, 40, 37))
                        self.assertTrue(pygame.image.tobytes(actual, "RGBA") ==
                                        pygame.image.tobytes(reference, "RGBA"))
