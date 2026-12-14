from array import array
import os
import unittest
from unittest.mock import Mock, patch, call

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from app import App
from assets import arcade
from main import Window
from settings import Settings
from soundtrack import loop_pcm


class ArcadeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))

    def test_font(self):
        self.assertTrue(all(arcade(16).metrics("ИГРАТЬНАСТРОЙКИЁ")))

    def test_resolution_arrows(self):
        settings = Settings()
        window = Window(settings)
        app = App(window, settings, Mock())
        app.mode = "settings"
        row = app.settings_menu.row_rects[0]
        with patch.object(settings, "save"):
            for offset, size in [(16, (1280, 720)), (204, (1024, 768))]:
                app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,
                    button=1, pos=(row.right-offset, row.centery)))
                self.assertEqual(window.screen.get_size(), size)
                self.assertEqual(window.to_virtual(window.screen.get_rect().center), (400, 300))

    def test_fullscreen_resolution(self):
        window = Window(Settings(resolution="1280x720"))
        window.settings.fullscreen = True
        with patch("pygame.display.set_mode", return_value=pygame.Surface((1280, 720))) as mode:
            window.apply_display()
            mode.assert_called_once_with((1280, 720), pygame.FULLSCREEN)
        self.assertEqual(window.offset, (160, 0))

    def test_unsupported_mode(self):
        settings = Settings()
        window = Window(settings)
        app = App(window, settings, Mock())
        settings.fullscreen = True
        with patch("pygame.display.set_mode", side_effect=[
                pygame.error("unsupported"), pygame.Surface((1024, 768))]) as mode, \
                patch.object(settings, "save") as save:
            app.settings_changed("fullscreen")
            self.assertEqual(mode.call_args_list, [
                call((1024, 768), pygame.FULLSCREEN), call((1024, 768))])
            self.assertFalse(settings.fullscreen)
            save.assert_called_once()

    def test_crossfade_stereo(self):
        raw = memoryview(array("h", range(200)))
        clip = array("h", loop_pcm(raw, 100, 2, 0.1, 0.6, 0.1))
        self.assertEqual(len(clip), 120)
        self.assertEqual(list(clip[:2]), [140, 141])
        self.assertEqual(list(clip[-2:]), [138, 139])
        self.assertEqual(clip[20], 40)

    def test_short_recording(self):
        with self.assertRaises(ValueError):
            loop_pcm(memoryview(array("h", [0]*10)), 100, 1, 0, 1)
