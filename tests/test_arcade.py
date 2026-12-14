import io
import wave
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
from audio import Audio
from soundtrack import decode_music


class ArcadeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))

    def test_font(self):
        self.assertTrue(all(arcade(16).metrics("ИГРАТЬНАСТРОЙКИЁ")))

    @patch("pygame.display.get_desktop_sizes", return_value=[(1920, 1080)])
    def test_resolution_arrows(self, _sizes):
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
        window = Window(Settings(resolution="960x720"))
        window.settings.fullscreen = True
        real_mode = pygame.display.set_mode
        with patch("pygame.display.set_mode", wraps=real_mode) as mode:
            window.apply_display()
            mode.assert_called_once_with((0, 0), pygame.FULLSCREEN)
        self.assertEqual(window.screen.get_size(), pygame.display.get_desktop_sizes()[0])
        window.settings.fullscreen = False
        window.apply_display()
        self.assertEqual(window.screen.get_size(), (960, 720))
        self.assertEqual(window.offset, (0, 0))

    def test_unsupported_mode(self):
        settings = Settings()
        window = Window(settings)
        app = App(window, settings, Mock())
        settings.fullscreen = True
        desktop = pygame.display.get_desktop_sizes()[0]
        with patch("pygame.display.set_mode", side_effect=[
                pygame.error("unsupported"), pygame.Surface(desktop)]) as mode, \
                patch.object(settings, "save") as save:
            app.settings_changed("fullscreen")
            self.assertEqual(mode.call_args_list, [
                call((0, 0), pygame.FULLSCREEN), call(desktop, pygame.NOFRAME)])
            self.assertTrue(settings.fullscreen)
            save.assert_called_once()

    def test_scene_changes_keep_playback_position(self):
        audio = Audio(Settings(music_enabled=False))
        self.addCleanup(audio.close)
        audio.settings.music_enabled = True
        audio.music = Mock()
        for scene in ("menu", "game", "result", "menu"):
            audio.scene_music(scene)
        audio.music.play.assert_called_once_with(loops=-1, fade_ms=600)
        audio.music.stop.assert_not_called()

    def test_short_recording(self):
        data = io.BytesIO()
        with wave.open(data, "wb") as file:
            file.setparams((1, 2, 8000, 0, "NONE", "NONE"))
            file.writeframes(bytes(16000))
        with self.assertRaises(ValueError):
            decode_music(data.getvalue())
