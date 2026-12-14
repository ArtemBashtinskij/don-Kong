from collections import defaultdict
import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from app import App
from hazards import FlameVent, Spikes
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

    def _cross(self, direction=1, jump=True, turn_back=False):
        game = self.game
        game.hats.clear()
        game.level.chain_balls.clear()
        game.player.reset(400 - 59 * direction, game.level.ground_y, invulnerable=0)
        game.jump_requested = jump
        keys = defaultdict(bool)
        keys[pygame.K_RIGHT if direction > 0 else pygame.K_LEFT] = True
        for frame in range(38):
            if frame == 18 and turn_back:
                keys.clear()
                keys[pygame.K_LEFT] = True
            game.update(1 / 60, keys)
        return game.score

    def test_jump_spikes_left(self):
        self.game.level.spikes.append(Spikes(400, self.game.level.ground_y, 58))
        self.assertEqual(self._cross(-1), self.game.config.jump_over_hat_score)

    def test_jump_active_flame(self):
        self.game.level.flame_vents.append(FlameVent(400, self.game.level.ground_y, 0))
        self.assertEqual(self._cross(), self.game.config.jump_over_hat_score)

    def test_jump_inactive_flame(self):
        self.game.level.flame_vents.append(FlameVent(400, self.game.level.ground_y, 2))
        self.assertEqual(self._cross(), 0)

    def test_overlapping_fire_scores_once(self):
        for x in (396, 400, 405):
            self.game.trails.add_fire(x, self.game.level.ground_y, 2, 0)
        self.assertEqual(self._cross(), self.game.config.jump_over_hat_score)

    def test_walking_into_spikes_only_costs_damage(self):
        self.game.level.spikes.append(Spikes(400, self.game.level.ground_y, 46))
        self.assertEqual(self._cross(jump=False), -self.game.config.damage_penalty)

    def test_return_to_takeoff_side(self):
        self.game.level.spikes.append(Spikes(400, self.game.level.ground_y, 46))
        self.assertLessEqual(self._cross(turn_back=True), 0)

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
