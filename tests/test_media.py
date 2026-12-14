import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
import assets
from app import App
from audio import Audio
from gui import EndMenu
from settings import Settings


class MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((800, 600))

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        patched = patch.object(assets, "CUSTOM", self.root)
        patched.start()
        self.addCleanup(patched.stop)
        assets.custom_sprite.cache_clear()
        self.addCleanup(assets.custom_sprite.cache_clear)

    def test_transparent_and_corrupt(self):
        image = pygame.Surface((8, 8), pygame.SRCALPHA)
        pygame.image.save(image, self.root / "player.png")
        (self.root / "cat.png").write_bytes(b"corrupt")
        for file in ("player.png", "cat.png", "none.png"):
            self.assertIsNone(assets.custom_sprite(file, (32, 42)))

    def test_aspect_and_feet(self):
        image = pygame.Surface((80, 40))
        image.fill("white")
        pygame.image.save(image, self.root / "player.png")
        sprite = assets.custom_sprite("player.png", (32, 42))
        self.assertEqual(sprite.get_bounding_rect(), pygame.Rect(0, 26, 32, 16))

    def test_missing_original(self):
        with patch.object(assets, "SPRITES_DIR", self.root):
            self.assertEqual(assets.load_kong_sprite("idle.png").get_size(), (144, 108))

    def test_music(self):
        folder = self.root / "custom/music"
        folder.mkdir(parents=True)
        with patch("audio.__file__", str(self.root / "audio.py")):
            (folder / "Smooth Criminal.mp3").write_bytes(b"bad")
            self.assertIsNone(Audio._local_track())
            with wave.open(str(folder / "Smooth Criminal.wav"), "wb") as track:
                track.setparams((1, 2, 44100, 0, "NONE", "NONE"))
                track.writeframes(bytes(8820))
            self.assertAlmostEqual(Audio._local_track().get_length(), 0.1, places=2)

    def test_title_and_results(self):
        app = App(Mock(), Settings(), Mock())
        self.assertEqual(app.mode, "title")
        app.draw(self.screen)
        enter = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
        app.handle_event(enter)
        self.assertEqual(app.mode, "menu")
        for won in (True, False):
            menu = EndMenu(won, 1000, 20, "normal", Mock())
            menu.draw(self.screen)
            self.assertEqual(menu.handle_event(enter), "restart")
            self.assertEqual(menu.handle_event(pygame.event.Event(
                pygame.KEYDOWN, key=pygame.K_ESCAPE)), "menu")
