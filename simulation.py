"""Проверка игрового цикла без запуска окна."""
from collections import defaultdict
import pygame
from game import Game
from game_config import load_game_config
from presentation import HAS_VIEWS


class SilentAudio:
    def start_music(self):
        pass

    stop_music = start_music

    def play(self, name):
        pass


def simulate(settings):
    """Проверить вступление, движение, прыжок и обновление объектов."""
    if HAS_VIEWS:
        import os
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        pygame.display.init()
        pygame.display.set_mode((800, 600))
        pygame.font.init()
    try:
        game = Game(settings, SilentAudio(), load_game_config())
        keys = defaultdict(bool)
        for _ in range(1200):
            game.update(1 / 60, keys)
            if game.state == "playing":
                break
        if game.state != "playing":
            raise RuntimeError("Игра не вышла из вступления")
        keys[pygame.K_d] = True
        game.jump_requested = True
        for _ in range(60):
            game.update(1 / 60, keys)
        return f"Состояние: {game.state}, жизни: {game.lives}, очки: {game.score}"
    finally:
        if HAS_VIEWS:
            pygame.quit()
