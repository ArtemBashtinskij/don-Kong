"""Подключение необязательного пакета отображения."""
from importlib import import_module
from pathlib import Path

HAS_VIEWS = (Path(__file__).parent / "views" / "__init__.py").is_file()


def view_class(module: str, name: str) -> type:
    """Без графического пакета модели остаются обычными классами."""
    if not HAS_VIEWS:
        return object
    return getattr(import_module(f"views.{module}"), name)


class SilentAnimator:
    """В режиме симуляции события анимации не влияют на физику."""

    def update(self, dt):
        pass

    def reset(self):
        pass

    begin_throw = set_angry = set_laughing = stop_laughing = reset


def animator(x, y):
    if not HAS_VIEWS:
        return SilentAnimator()
    from kong import Kong
    return Kong(x, y)
