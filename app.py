"""Переключение сцен: меню, настройки, игра, пауза и финал."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from audio import Audio
from game import Game
from game_config import load_game_config
from settings import Settings
from session_results import make_result, save_result

if TYPE_CHECKING:  # pragma: no cover
    from gui import EndMenu
    from main import Window


class App:
    def __init__(self, window: "Window", settings: Settings, audio: Audio, player_name: str = "Player") -> None:
        from gui import (CatalogMenu, ControlsMenu, HUD, MainMenu, MenuBackdrop,
                         PauseMenu, SettingsMenu)
        self.window = window
        self.player_name = player_name
        self.result_saved = False
        self.settings = settings
        self.audio = audio
        self.quit_requested = False

        self.config = load_game_config()
        self.backdrop = MenuBackdrop(self.config)
        self.main_menu = MainMenu(self.backdrop, audio.play)
        self.settings_menu = SettingsMenu(
            settings,
            self.backdrop,
            self.settings_changed,
            audio.play,
        )
        self.controls_menu = ControlsMenu(self.backdrop, audio.play, self.config)
        self.hats_menu = CatalogMenu("hats", self.config, self.backdrop, audio.play)
        self.powerups_menu = CatalogMenu(
            "powerups", self.config, self.backdrop, audio.play
        )
        self.pause_menu = PauseMenu(audio.play)
        self.hud = HUD(self.config)

        self.message = ""
        self.message_time = 0.0
        self.debug_menu = None
        self.mode = "title"
        self.game: Game | None = None
        self.paused = False
        self.end_menu: EndMenu | None = None
        self.end_delay = 0.0

    # ------------------------------------------------------------------ сцены
    def start_game(self) -> None:
        self.result_saved = False
        self.audio.scene_music("game")
        self.game = Game(self.settings, self.audio, self.config)
        self.mode = "game"
        self.paused = False
        self.end_menu = None
        self.end_delay = 0.0

    def go_to_menu(self) -> None:
        self.mode = "menu"
        self.game = None
        self.paused = False
        self.end_menu = None
        self.end_delay = 0.0
        self.audio.scene_music("menu")

    def settings_changed(self, key: str) -> None:
        if key == "fullscreen" or (key == "resolution" and not self.settings.fullscreen):
            self.window.apply_display()
        if key == "resolution" and self.settings.fullscreen:
            self.message = "Размер окна применится после выхода из полного экрана (F11)"
            self.message_time = 3.0
        self.settings.save()
        if key in {"sound", "volume", "music", "music_volume"}:
            self.audio.apply_settings()

    def _choose_music(self):
        try:
            import tkinter as tk
            from tkinter import filedialog
        except ImportError:
            self.message = "Перетащите файл в окно игры. Tkinter недоступен."
            self.message_time = 5
            return
        fullscreen = self.settings.fullscreen
        try:
            if fullscreen:
                self.settings.fullscreen = False
                self.window.apply_display()
            root = tk.Tk()
            try:
                root.withdraw()
                root.attributes("-topmost", True)
                filename = filedialog.askopenfilename(
                    parent=root, title="Добавить свою музыку",
                    filetypes=[("Музыка", "*.mp3 *.ogg *.wav"), ("Все файлы", "*")])
            finally:
                root.destroy()
        except tk.TclError:
            self.message = "Диалог недоступен. Перетащите файл в окно игры."
            self.message_time = 5
            return
        finally:
            if fullscreen:
                self.settings.fullscreen = True
                self.window.apply_display()
        if filename:
            self.message = self.audio.import_recording(filename, "menu")
            self.message_time = 4

    # ----------------------------------------------------------------- events
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F3:
            if self.debug_menu is None:
                self._handle_global_action("debug")
            else:
                self.debug_menu = None
            return
        if self.debug_menu is not None:
            if self.debug_menu.handle_event(event):
                self.debug_menu = None
            return
        if event.type == pygame.DROPFILE:
            scene = "menu" if self.game is None else "game"
            if self.game is not None and self.game.state == "game_over":
                scene = "defeat"
            elif self.end_menu is not None:
                scene = "result"
            self.message = self.audio.import_recording(event.file, scene)
            self.message_time = 4.0
            return
        if self.mode == "title":
            if ((event.type == pygame.KEYDOWN and event.key in
                 (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE))
                    or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1)):
                self.audio.play("select")
                self.mode = "menu"
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.quit_requested = True
            return
        if self.mode == "menu":
            action = self.main_menu.handle_event(event)
            if action:
                self._handle_global_action(action)
            return

        if self.mode == "settings":
            action = self.settings_menu.handle_event(event)
            if action == "import_music":
                self._choose_music()
            elif action == "back":
                self.settings.save()
                self.mode = "menu"
            return

        if self.mode == "controls":
            action = self.controls_menu.handle_event(event)
            if action == "back":
                self.mode = "menu"
            return

        if self.mode == "hats":
            action = self.hats_menu.handle_event(event)
            if action == "back":
                self.mode = "menu"
            return

        if self.mode == "powerups":
            action = self.powerups_menu.handle_event(event)
            if action == "back":
                self.mode = "menu"
            return

        if self.mode != "game" or self.game is None:
            return

        if self.paused:
            action = self.pause_menu.handle_event(event)
            if action:
                self._handle_global_action(action)
            return

        if self.end_menu is not None:
            action = self.end_menu.handle_event(event)
            if action:
                self._handle_global_action(action)
            return

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                if self.game.state == "playing":
                    self.paused = True
                    self.pause_menu.reset()
                    self.game.jump_requested = False
                    self.audio.play("pause")
                return
            if event.key == pygame.K_r and self.game.state == "playing":
                self.result_saved = False
                self.game.start_new_game()
                return

        self.game.handle_event(event)

    def _handle_global_action(self, action: str) -> None:
        if action == "play" or action == "restart":
            self.start_game()
        elif action == "debug":
            from views.debug_menu import DebugMenu
            self.debug_menu = DebugMenu(self.config)
        elif action == "settings":
            self.mode = "settings"
            self.settings_menu.reset()
        elif action == "controls":
            self.mode = "controls"
        elif action == "hats":
            self.mode = "hats"
        elif action == "powerups":
            self.mode = "powerups"
        elif action == "menu":
            self.go_to_menu()
        elif action == "resume":
            if self.game is not None:
                self.paused = False
                self.game.jump_requested = False
        elif action == "quit":
            self.quit_requested = True

    # ----------------------------------------------------------------- update
    def update(self, dt: float) -> None:
        if self.debug_menu is not None:
            self.debug_menu.update(dt)
            return
        self.message_time = max(0, self.message_time - dt)
        self.backdrop.update(dt)

        if self.mode == "menu":
            self.main_menu.update(dt)
            return
        if self.mode == "settings":
            self.settings_menu.update(dt)
            return
        if self.mode == "controls":
            self.controls_menu.update(dt)
            return
        if self.mode == "hats":
            self.hats_menu.update(dt)
            return
        if self.mode == "powerups":
            self.powerups_menu.update(dt)
            return
        if self.mode != "game" or self.game is None:
            return

        if self.paused:
            self.pause_menu.update(dt)
            return

        if self.end_menu is not None:
            self.end_menu.update(dt)
            self.game.update(dt, pygame.key.get_pressed())
            return

        keys = pygame.key.get_pressed()
        self.game.update(dt, keys)
        if self.game.state in {"won", "game_over"}:
            if not self.result_saved:
                self._save_finished_session()
            self.end_delay += dt
            if self.end_delay >= 0.75 and self.end_menu is None:
                if self.game.state == "won":
                    self.audio.scene_music("result")
                from gui import EndMenu
                self.end_menu = EndMenu(
                    won=self.game.state == "won",
                    score=self.game.score,
                    elapsed=self.game.elapsed,
                    sound=self.audio.play,
                    destroyed=self.game.hats_destroyed,
                    jumped=self.game.hats_jumped,
                    lives=self.game.lives,
                    damage=self.game.damage_taken,
                )

    def _save_finished_session(self) -> None:
        """Write one JSON file per completed session, even on a restart."""
        if self.game is None or self.result_saved:
            return
        self.result_saved = True
        result = make_result(
            player=self.player_name,
            difficulty="normal",
            state=self.game.state,
            score=self.game.score,
            elapsed=self.game.elapsed,
            lives=self.game.lives,
            destroyed=self.game.hats_destroyed,
            jumped=self.game.hats_jumped,
            damage=self.game.damage_taken,
        )
        try:
            save_result(result)
        except OSError:
            # A read-only directory should not crash the game.
            pass

    # ------------------------------------------------------------------ render
    def draw(self, surface: pygame.Surface) -> None:
        if self.debug_menu is not None:
            self.debug_menu.draw(surface)
            return
        self._draw_scene(surface)
        if self.message_time:
            from gui import draw_text, tile, CREAM
            tile(surface, pygame.Rect(88, 12, 624, 36), "#142034", "#79cfcf", "#080e20")
            draw_text(surface, self.message, 16, CREAM, (400, 30), anchor="center", bold=True)

    def _draw_scene(self, surface: pygame.Surface) -> None:
        if self.mode == "title":
            from views.skyline import title_screen
            title_screen(surface, self.backdrop.time)
            return
        if self.mode == "menu":
            self.main_menu.draw(surface)
            return
        if self.mode == "settings":
            self.settings_menu.draw(surface)
            return
        if self.mode == "controls":
            self.controls_menu.draw(surface)
            return
        if self.mode == "hats":
            self.hats_menu.draw(surface)
            return
        if self.mode == "powerups":
            self.powerups_menu.draw(surface)
            return

        if self.game is None:
            surface.fill((5, 9, 15))
            return

        if self.end_menu is not None:
            self.end_menu.draw(surface)
            return
        self.game.draw(surface)
        if self.game.state != "intro" and self.end_menu is None:
            self.hud.draw(surface, self.game)
        if self.paused:
            self.pause_menu.draw(surface)

    def close(self) -> None:
        self.settings.save()
        self.audio.close()
