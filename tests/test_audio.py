import os
import unittest

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from audio import Audio
from settings import Settings


class SoundTests(unittest.TestCase):
    def test_audio_samples(self):
        audio = Audio(Settings())
        try:
            for name in ("jump", "laugh", "game_over"):
                self.assertTrue(any(audio.sounds[name].get_raw()))
            self.assertAlmostEqual(audio.sounds["jump"].get_length(), 0.14, places=2)
            self.assertGreater(audio.sounds["laugh"].get_length(), 0.5)
        finally:
            audio.close()
