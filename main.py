"""DON KONG: Шляпная лихорадка.

Здесь находится только запуск приложения и логика окна:
создание дисплея, масштабирование виртуального кадра 800×600 под любое
разрешение, полноэкранный режим и главный цикл. Меню, игровая логика,
шляпы и игрок живут в отдельных модулях.

Управление:
    F11 / Alt+Enter — полноэкранный режим.
    В игре: A/D или ←/→ — движение, W/S или ↑/↓ — лестницы,
    Пробел/X — прыжок, Esc/P — пауза.
"""

from __future__ import annotations

import math
import pygame

from cli import apply_arguments, build_parser
from app import App
from presentation import HAS_VIEWS
from audio import Audio
from settings import FPS, HEIGHT, TITLE, WIDTH, Settings, window_sizes, resolution_name


class Window:
    """Физическое окно и виртуальный холст 800×600."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.screen = pygame.display.get_surface()
        self.scale = 1.0
        self.offset = (0, 0)
        self.destination = (WIDTH, HEIGHT)
        self.fps_font = pygame.font.SysFont("dejavusans,freesans,sans", 12, bold=True)
        self.apply_display()
        pygame.display.set_caption(TITLE)

    def apply_display(self) -> None:
        desktop = pygame.display.get_desktop_sizes()[0]
        if self.settings.fullscreen:
            try:
                # Полноэкранный режим работает в родном разрешении монитора.
                self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            except pygame.error:
                self.screen = pygame.display.set_mode(desktop, pygame.NOFRAME)
                pygame.display.set_window_position((0, 0))
        else:
            size = self.settings.resolution_tuple
            choices = window_sizes(desktop)
            if size not in choices:
                size = choices[-1]
                self.settings.resolution = resolution_name(size)
            try:
                self.screen = pygame.display.set_mode(size)
            except pygame.error:
                self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
                self.settings.resolution = f"{WIDTH}x{HEIGHT}"
            pygame.display.set_window_position((pygame.WINDOWPOS_CENTERED,) * 2)
        self._update_transform()

    def _update_transform(self) -> None:
        self.screen = pygame.display.get_surface() or self.screen
        screen_width, screen_height = self.screen.get_size()
        self.scale = min(screen_width / WIDTH, screen_height / HEIGHT)
        destination_width = max(1, int(WIDTH * self.scale))
        destination_height = max(1, int(HEIGHT * self.scale))
        self.destination = (destination_width, destination_height)
        self.offset = (
            (screen_width - destination_width) // 2,
            (screen_height - destination_height) // 2,
        )

    def canvas(self) -> pygame.Surface:
        # Отдельная поверхность фиксированного размера: все сцены рисуют
        # только в неё и ничего не знают о реальном разрешении окна.
        surface = getattr(self, "_canvas", None)
        if surface is None:
            surface = pygame.Surface((WIDTH, HEIGHT)).convert()
            self._canvas = surface
        return surface

    def present(self) -> None:
        canvas = self.canvas()
        self.screen.fill((0, 0, 0))
        if self.destination == (WIDTH, HEIGHT):
            self.screen.blit(canvas, self.offset)
        else:
            # Целый множитель сохраняет сетку пикселей. Для дробного
            # сначала увеличиваем без размытия, затем фильтруем вниз.
            factor = min(3, max(1, math.ceil(self.scale)))
            source = canvas
            if factor > 1:
                size = WIDTH * factor, HEIGHT * factor
                if getattr(self, "_pixel_size", None) != size:
                    self._pixel_size = size
                    self._pixels = pygame.Surface(size).convert()
                source = pygame.transform.scale(canvas, size, self._pixels)
            scaled = (source if source.get_size() == self.destination else
                      pygame.transform.smoothscale(source, self.destination))
            self.screen.blit(scaled, self.offset)
        pygame.display.flip()

    def to_virtual(self, position: tuple[int, int]) -> tuple[int, int]:
        x = (position[0] - self.offset[0]) / max(0.001, self.scale)
        y = (position[1] - self.offset[1]) / max(0.001, self.scale)
        return round(x), round(y)

    def map_event(self, event: pygame.event.Event) -> pygame.event.Event:
        if event.type in (
            pygame.MOUSEMOTION,
            pygame.MOUSEBUTTONDOWN,
            pygame.MOUSEBUTTONUP,
        ):
            data = dict(event.dict)
            data["pos"] = self.to_virtual(event.pos)
            if "rel" in data:
                data["rel"] = (
                    round(event.rel[0] / max(0.001, self.scale)),
                    round(event.rel[1] / max(0.001, self.scale)),
                )
            return pygame.event.Event(event.type, data)
        return event

    def draw_fps(self, fps: float) -> None:
        canvas = self.canvas()
        image = self.fps_font.render(f"FPS {fps:4.1f}", True, (231, 221, 194))
        background = pygame.Surface((image.get_width() + 10, image.get_height() + 6), pygame.SRCALPHA)
        background.fill((3, 8, 14, 170))
        x = WIDTH - background.get_width() - 8
        y = HEIGHT - background.get_height() - 6
        canvas.blit(background, (x, y))
        canvas.blit(image, (x + 5, y + 3))


def main() -> None:
    parser = build_parser()
    parser.add_argument("--smoke-test", action="store_true", help="Проверить запуск графики и выйти")
    args = parser.parse_args()
    if args.smoke_test and not HAS_VIEWS:
        raise RuntimeError("Отсутствует пакет views")
    if args.simulate or not HAS_VIEWS:
        from simulation import simulate
        settings = Settings.load()
        apply_arguments(args, settings)
        if not HAS_VIEWS and not args.simulate:
            print("Графический модуль отсутствует. Запускается проверка логики.")
        print(simulate(settings))
        return
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()

    settings = Settings.load()
    apply_arguments(args, settings)
    window = Window(settings)
    audio = Audio(settings)
    app = App(window, settings, audio, player_name=args.player)
    clock = pygame.time.Clock()
    running = True

    try:
        if args.smoke_test:
            app.draw(window.canvas())
            app.start_game()
            app.draw(window.canvas())
            window.present()
            return
        while running:
            # Ограничиваем dt, чтобы после перетаскивания окна физика
            # не телепортировала персонажа сквозь балки.
            dt = min(clock.tick(FPS) / 1000.0, 0.05)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    break

                if event.type == pygame.WINDOWSIZECHANGED:
                    window._update_transform()
                    continue

                if event.type == pygame.KEYDOWN:
                    is_f11 = event.key == pygame.K_F11
                    is_alt_enter = event.key in (
                        pygame.K_RETURN,
                        pygame.K_KP_ENTER,
                    ) and bool(event.mod & pygame.KMOD_ALT)
                    if is_f11 or is_alt_enter:
                        settings.fullscreen = not settings.fullscreen
                        app.settings_changed("fullscreen")
                        continue

                app.handle_event(window.map_event(event))

            if app.quit_requested:
                running = False

            if not running:
                break

            app.update(dt)
            canvas = window.canvas()
            app.draw(canvas)
            if settings.show_fps:
                window.draw_fps(clock.get_fps())
            window.present()
    finally:
        app.close()
        pygame.quit()


if __name__ == "__main__":
    main()
