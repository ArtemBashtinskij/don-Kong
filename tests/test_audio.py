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

    def test_defeat_clip_and_music_restart(self):
        audio = Audio(Settings())
        try:
            clip = audio.sounds["game_over"]
            self.assertAlmostEqual(clip.get_length(), 1.46, delta=0.1)
            audio.scene_music("game")
            audio.stop_music()
            audio.play("game_over")
            self.assertEqual(clip.get_num_channels(), 1)
            self.assertEqual(audio.music.get_num_channels(), 0)
            audio.scene_music("game")
            self.assertEqual(clip.get_num_channels(), 0)
            self.assertEqual(audio.music.get_num_channels(), 1)
        finally:
            audio.close()
