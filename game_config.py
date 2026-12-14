"""Чтение игрового конфига game_config.ini.

Конфиг намеренно отделен от настроек окна: здесь живут цвета и поведение
шляп, очки за разрушение, длительности способностей, параметры башни,
ловушек и камеры.
"""

from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
CONFIG_FILE = ROOT_DIR / "game_config.ini"

Color = tuple[int, int, int]

HAT_EFFECTS = {"normal", "death", "glitch", "fire", "slime", "electric"}
HAT_SHAPES = ("normal", "double", "ghost", "jumping")


@dataclass(frozen=True)
class HatDefinition:
    key: str
    name: str
    body: Color
    highlight: Color
    dark: Color
    band: Color
    effect: str
    destroy_score: int
    speed: float
    score_min: int = 0
    score_max: int = 0
    stun: float = 0.0
    trail_lifetime: float = 2.6
    trail_interval: float = 0.42

    def points(self, rng) -> int:
        """Очки за разрушение. Глючная шляпа каждый раз разная."""
        if self.effect == "glitch":
            return rng.randint(min(self.score_min, self.score_max), max(self.score_min, self.score_max))
        return self.destroy_score


@dataclass(frozen=True)
class PowerupDefinition:
    key: str
    name: str
    duration: float
    description: str
    color: Color
    weight: int


@dataclass(frozen=True)
class CameraConfig:
    intro_hold: float = 1.1
    intro_descent: float = 2.2
    follow_smoothing: float = 6.5


@dataclass(frozen=True)
class TowerConfig:
    platforms: int = 29
    top_y: float = 200.0
    spacing: float = 185.0
    checkpoint_every: int = 4
    hazard_density: float = 0.85
    seed: int = 73


@dataclass(frozen=True)
class SpawnConfig:
    interval_min: float = 8.0
    interval_max: float = 14.0
    lifetime: float = 18.0
    vertical_range: float = 330.0
    horizontal_range: float = 330.0


@dataclass(frozen=True)
class GameConfig:
    hats: tuple[HatDefinition, ...]
    powerups: tuple[PowerupDefinition, ...]
    jump_over_hat_score: int
    under_jumping_hat_score: int
    victory_score: int
    damage_penalty: int
    hat_shapes: tuple[str, ...]
    hat_shape_weights: tuple[int, ...]
    camera: CameraConfig
    tower: TowerConfig
    spawn: SpawnConfig

    def powerup(self, key: str) -> PowerupDefinition:
        for item in self.powerups:
            if item.key == key:
                return item
        return self.powerups[0]


_FALLBACK_HATS = (
    HatDefinition(
        "crimson", "Алая шляпа", (128, 42, 55), (183, 83, 92),
        (75, 25, 39), (224, 173, 78), "normal", 150, 1.0,
    ),
    HatDefinition(
        "navy", "Синяя шляпа", (50, 65, 108), (91, 113, 160),
        (28, 34, 67), (219, 167, 77), "normal", 200, 1.08,
    ),
    HatDefinition(
        "olive", "Оливковая шляпа", (94, 72, 45), (142, 112, 68),
        (55, 40, 28), (235, 188, 90), "normal", 100, 0.92,
    ),
    HatDefinition(
        "charcoal", "Угольная шляпа", (66, 68, 76), (111, 112, 117),
        (37, 38, 44), (220, 166, 75), "normal", 250, 1.15,
    ),
    HatDefinition(
        "death", "Чёрная смерть", (25, 24, 29), (78, 77, 89),
        (7, 7, 10), (116, 108, 120), "death", -500, 1.12,
    ),
    HatDefinition(
        "glitch", "Глючная шляпа", (46, 216, 156), (255, 96, 216),
        (14, 38, 44), (255, 230, 93), "glitch", 0, 1.03,
        score_min=-1000, score_max=5000,
    ),
    HatDefinition(
        "burning", "Горящая шляпа", (204, 76, 35), (255, 172, 79),
        (105, 30, 20), (255, 222, 100), "fire", 300, 1.02,
        trail_lifetime=2.6,
    ),
    HatDefinition(
        "slimy", "Склизкая шляпа", (50, 80, 47), (106, 156, 80),
        (20, 36, 25), (118, 206, 142), "slime", 300, 0.62,
        trail_lifetime=4.0,
    ),
    HatDefinition(
        "electric", "Электрошляпа", (58, 88, 170), (125, 190, 255),
        (25, 34, 75), (255, 236, 129), "electric", 500, 1.18, stun=2.0,
    ),
)

_FALLBACK_POWERUPS = (
    PowerupDefinition(
        "hammer", "Молоток", 10.0,
        "Автоматически бьёт и разрушает шляпы вокруг игрока.",
        (246, 185, 81), 26,
    ),
    PowerupDefinition(
        "steel_boots", "Стальные сапоги", 30.0,
        "Прыжок на шляпу сверху разрушает её.",
        (178, 197, 214), 24,
    ),
    PowerupDefinition(
        "extra_life", "Дополнительная жизнь", 0.0,
        "Мгновенно добавляет одно сердце.",
        (228, 92, 103), 12,
    ),
    PowerupDefinition(
        "speed", "Ускорение", 15.0,
        "Быстрее бег и подъём по лестницам.",
        (116, 205, 181), 20,
    ),
    PowerupDefinition(
        "steel_skin", "Стальная кожа", 25.0,
        "Поглощает один удар без потери жизни и возврата на чекпоинт.",
        (163, 181, 199), 18,
    ),
)


def _color(raw: str, fallback: Color) -> Color:
    try:
        parts = [int(part.strip()) for part in raw.split(",")]
        if len(parts) != 3:
            return fallback
        return tuple(max(0, min(255, part)) for part in parts)  # type: ignore[return-value]
    except (TypeError, ValueError):
        return fallback


def _number(section: configparser.SectionProxy, key: str, fallback: float) -> float:
    try:
        return float(section.get(key, fallback))
    except (TypeError, ValueError):
        return fallback


def _integer(section: configparser.SectionProxy, key: str, fallback: int) -> int:
    try:
        return int(float(section.get(key, fallback)))
    except (TypeError, ValueError):
        return fallback


def _keys(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",") if part.strip()]


def _fallback_hat(key: str, position: int) -> HatDefinition:
    for definition in _FALLBACK_HATS:
        if definition.key == key:
            return definition
    return _FALLBACK_HATS[position % len(_FALLBACK_HATS)]


def _color_or(section: configparser.SectionProxy, key: str, fallback: Color) -> Color:
    raw = section.get(key)
    return _color(raw, fallback) if raw else fallback


def load_game_config(path: Path = CONFIG_FILE) -> GameConfig:
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str  # type: ignore[assignment]
    try:
        with path.open("r", encoding="utf-8") as stream:
            parser.read_file(stream)
    except (OSError, configparser.Error):
        return GameConfig(
            hats=_FALLBACK_HATS,
            powerups=_FALLBACK_POWERUPS,
            jump_over_hat_score=100,
            under_jumping_hat_score=200,
            victory_score=10000,
            damage_penalty=1000,
            hat_shapes=HAT_SHAPES,
            hat_shape_weights=(55, 18, 12, 15),
            camera=CameraConfig(),
            tower=TowerConfig(),
            spawn=SpawnConfig(),
        )

    hats: list[HatDefinition] = []
    order = parser.get(
        "hats", "order",
        fallback="crimson, navy, olive, charcoal, death, glitch, burning, slimy, electric",
    )
    for key in _keys(order):
        section_name = f"hat:{key}"
        if not parser.has_section(section_name):
            continue
        section = parser[section_name]
        fallback = _fallback_hat(key, len(hats))
        effect = section.get("effect", fallback=fallback.effect).strip().lower()
        if effect not in HAT_EFFECTS:
            effect = "normal"
        destroy_score = _integer(section, "destroy_score", fallback.destroy_score)
        score_min = _integer(section, "score_min", destroy_score)
        score_max = _integer(section, "score_max", destroy_score)
        if effect == "glitch":
            score_min, score_max = sorted((score_min, score_max))
        else:
            score_min = score_max = destroy_score
        hats.append(
            HatDefinition(
                key=key,
                name=section.get("name", fallback=fallback.name),
                body=_color_or(section, "body", fallback.body),
                highlight=_color_or(section, "highlight", fallback.highlight),
                dark=_color_or(section, "dark", fallback.dark),
                band=_color_or(section, "band", fallback.band),
                effect=effect,
                destroy_score=destroy_score,
                speed=max(0.2, _number(section, "speed", fallback.speed)),
                score_min=score_min,
                score_max=score_max,
                stun=max(0.0, _number(section, "stun", fallback.stun)),
                trail_lifetime=max(
                    0.2, _number(section, "trail_lifetime", fallback.trail_lifetime)
                ),
                trail_interval=max(
                    0.08, _number(section, "trail_interval", fallback.trail_interval)
                ),
            )
        )
    if not hats:
        hats = list(_FALLBACK_HATS)

    shapes = tuple(
        shape for shape in _keys(parser.get("hats", "shapes", fallback=",".join(HAT_SHAPES)))
        if shape in HAT_SHAPES
    ) or HAT_SHAPES
    # Веса разбираются отдельно: configparser не умеет списки.
    raw_weight_strings = _keys(
        parser.get("hats", "shape_weights", fallback="55, 18, 12, 15")
    )
    shape_weights: list[int] = []
    for index, raw in enumerate(raw_weight_strings[: len(shapes)]):
        try:
            shape_weights.append(max(1, int(float(raw))))
        except ValueError:
            shape_weights.append(10)
    while len(shape_weights) < len(shapes):
        shape_weights.append(10)

    powerups: list[PowerupDefinition] = []
    porder = parser.get("powerups", "order", fallback="")
    for key in _keys(porder):
        section_name = f"powerup:{key}"
        if not key or not parser.has_section(section_name):
            continue
        section = parser[section_name]
        fallback = _FALLBACK_POWERUPS[len(powerups) % len(_FALLBACK_POWERUPS)]
        color = _color_or(section, "color", fallback.color)
        powerups.append(
            PowerupDefinition(
                key=key,
                name=section.get("name", fallback=fallback.name),
                duration=max(0.0, _number(section, "duration", fallback.duration)),
                description=section.get("description", fallback=fallback.description),
                color=color,
                weight=max(1, _integer(section, "weight", fallback.weight)),
            )
        )
    if not powerups:
        powerups = list(_FALLBACK_POWERUPS)

    scoring = parser["scoring"] if parser.has_section("scoring") else None
    jump_score = _integer(scoring, "jump_over_hat", 100) if scoring else 100
    under_score = _integer(scoring, "under_jumping_hat", 200) if scoring else 200
    victory_score = _integer(scoring, "victory", 10000) if scoring else 10000
    damage_penalty = _integer(scoring, "damage_penalty", 1000) if scoring else 1000

    camera_section = parser["camera"] if parser.has_section("camera") else None
    camera = CameraConfig(
        intro_hold=_number(camera_section, "intro_hold", 1.1) if camera_section else 1.1,
        intro_descent=_number(camera_section, "intro_descent", 2.2) if camera_section else 2.2,
        follow_smoothing=(
            _number(camera_section, "follow_smoothing", 6.5) if camera_section else 6.5
        ),
    )

    tower_section = parser["tower"] if parser.has_section("tower") else None
    tower = TowerConfig(
        platforms=max(5, _integer(tower_section, "platforms", 29)) if tower_section else 29,
        top_y=_number(tower_section, "top_y", 200.0) if tower_section else 200.0,
        spacing=max(150.0, _number(tower_section, "spacing", 185.0)) if tower_section else 185.0,
        checkpoint_every=(
            max(1, _integer(tower_section, "checkpoint_every", 4)) if tower_section else 4
        ),
        hazard_density=(
            max(0.0, min(1.0, _number(tower_section, "hazard_density", 0.85)))
            if tower_section else 0.85
        ),
        seed=_integer(tower_section, "seed", 73) if tower_section else 73,
    )

    spawn_section = parser["powerup_spawn"] if parser.has_section("powerup_spawn") else None
    spawn = SpawnConfig(
        interval_min=_number(spawn_section, "interval_min", 8.0) if spawn_section else 8.0,
        interval_max=_number(spawn_section, "interval_max", 14.0) if spawn_section else 14.0,
        lifetime=_number(spawn_section, "lifetime", 18.0) if spawn_section else 18.0,
        vertical_range=_number(spawn_section, "vertical_range", 330.0) if spawn_section else 330.0,
        horizontal_range=_number(spawn_section, "horizontal_range", 330.0) if spawn_section else 330.0,
    )
    if spawn.interval_max < spawn.interval_min:
        spawn = SpawnConfig(
            spawn.interval_min,
            spawn.interval_min,
            spawn.lifetime,
            spawn.vertical_range,
            spawn.horizontal_range,
        )

    return GameConfig(
        hats=tuple(hats),
        powerups=tuple(powerups),
        jump_over_hat_score=max(0, jump_score),
        under_jumping_hat_score=max(0, under_score),
        victory_score=max(0, victory_score),
        damage_penalty=max(0, damage_penalty),
        hat_shapes=shapes,
        hat_shape_weights=tuple(shape_weights),
        camera=camera,
        tower=tower,
        spawn=spawn,
    )
