import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from app import App
from settings import Settings


class GameplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))
        cls.app = App(Mock(), Settings(), Mock(), player_name="Ира")

    def setUp(self):
        self.app.start_game()
        self.game = self.app.game
        self.game.state = "playing"
        self.game.player.invulnerable = 0
        self.game.audio.reset_mock()

    def test_rescue_cat(self):
        game = self.game
        game.player.x = game.level.goal_x
        game.player.y = game.level.goal_y
        game.update(1 / 60, pygame.key.get_pressed())
        self.assertEqual(game.state, "won")
        self.assertGreaterEqual(game.score, game.config.victory_score)

    def test_jump_sound(self):
        self.game._handle_player_events(["jump"])
        self.game.audio.play.assert_called_once_with("jump")

    @patch("app.save_result")
    def test_final_hit(self, save):
        self.game.lives = 1
        self.game._damage()
        self.game.audio.stop_music.assert_called_once()
        for _ in range(60):
            self.app.update(1 / 60)
        save.assert_called_once()
        self.assertEqual(save.call_args.args[0]["outcome"], "game_over")
        self.game.audio.play.assert_called_once_with("game_over")
        self.assertIsNotNone(self.app.end_menu)
        self.game.audio.scene_music.assert_not_called()
        self.app.start_game()
        self.app.audio.scene_music.assert_called_once_with("game")

    def test_nonfinal_hit_keeps_music(self):
        self.game.lives = 2
        self.game._damage()
        self.game.audio.stop_music.assert_not_called()
        self.game.audio.play.assert_any_call("hit")
        self.assertNotIn(("game_over",), [call.args for call in self.game.audio.play.call_args_list])

    @patch("app.save_result")
    def test_win(self, save):
        self.game.player.x = self.game.level.goal_x
        self.game.player.y = self.game.level.goal_y
        self.game.player.on_ground = True
        self.game.hats.clear()
        self.app.update(0.1)
        self.assertEqual(save.call_args.args[0]["outcome"], "won")

    def test_armor_absorbs_once(self):
        self.game.apply_powerup(self.game.config.powerup("steel_skin"))
        lives = self.game.lives
        self.game._take_hazard_hit("trap")
        self.assertEqual(self.game.lives, lives)
        self.assertNotIn("steel_skin", self.game.effects)
        self.game.player.invulnerable = 0
        self.game._take_hazard_hit("trap")
        self.assertEqual(self.game.lives, lives - 1)

    def test_effects_render_and_expire(self):
        frame = pygame.Surface((800, 600))
        self.game.camera_y = self.game.player.y - 500
        for key in ("hammer", "steel_boots", "steel_skin"):
            with self.subTest(key=key):
                self.game.draw(frame)
                before = pygame.image.tobytes(frame, "RGB")
                self.game.apply_powerup(self.game.config.powerup(key))
                self.game.particles.clear()
                self.game.texts.clear()
                self.game.draw(frame)
                self.assertFalse(before == pygame.image.tobytes(frame, "RGB"))
                self.game._update_effects(999)
                self.assertNotIn(key, self.game.effects)
