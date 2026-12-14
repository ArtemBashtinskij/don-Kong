import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from app import App
from audio import Audio
from settings import Settings


class MusicImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))

    def test_button_opens_picker(self):
        app = App(Mock(), Settings(), Mock())
        app.mode = "settings"
        rows = dict(app.settings_menu.ROWS)
        self.assertNotIn("difficulty", rows)
        rect = app.settings_menu.row_rects[list(rows).index("import_music")]
        with patch.object(app, "_choose_music") as choose:
            app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
            choose.assert_called_once()
            app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
            self.assertEqual(choose.call_count, 2)

    def test_replace_persist_and_reject(self):
        with tempfile.TemporaryDirectory() as d, patch("audio.__file__", str(Path(d)/"audio.py")):
            path = Path(d)/"моя музыка.wav"
            audio = Audio(Settings(music_enabled=False))
            self.addCleanup(audio.close)
            for seconds in (6, 10):
                with wave.open(str(path), "wb") as file:
                    file.setparams((1, 2, 8000, 0, "NONE", "NONE"))
                    file.writeframes(b"\x00\x10\x00\xf0" * (4000 * seconds))
                audio.import_recording(str(path), "game")
                self.assertEqual(set(audio.loops), {"menu", "game", "result"})
                self.assertIs(audio.music, audio.loops["game"])
                self.assertAlmostEqual(audio.music.get_length(), seconds * 0.6 - 0.12, places=2)
            previous = audio.music
            path.write_bytes(b"broken")
            audio.import_recording(str(path), "game")
            self.assertIs(previous, audio.music)
            restored = Audio(Settings(music_enabled=False))
            self.addCleanup(restored.close)
            self.assertEqual(restored.loops["game"].get_length(), previous.get_length())
