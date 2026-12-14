"""Persist finished game sessions as independent JSON records."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from user_data import data_dir
from typing import Any

RESULTS_DIR = data_dir(__file__) / "results"


def make_result(*, player: str, difficulty: str, state: str, score: int,
                elapsed: float, lives: int, destroyed: int,
                jumped: int, damage: int) -> dict[str, Any]:
    """Build a JSON-serializable game session summary."""
    if state not in {"won", "game_over"}:
        raise ValueError("Only completed games can be saved")
    return {
        "player": player.strip() or "Player",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "difficulty": difficulty,
        "outcome": state,
        "score": int(score),
        "elapsed_seconds": round(float(elapsed), 2),
        "remaining_lives": int(lives),
        "hats_destroyed": int(destroyed),
        "hats_jumped": int(jumped),
        "damage_taken": int(damage),
    }


def save_result(result: dict[str, Any], directory: Path = RESULTS_DIR) -> Path:
    """Save a result atomically, retaining prior sessions."""
    from uuid import uuid4

    directory.mkdir(parents=True, exist_ok=True)
    file_path = directory / f"session_{uuid4().hex}.json"
    temporary = file_path.with_suffix(".tmp")
    try:
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
        temporary.replace(file_path)
    finally:
        temporary.unlink(missing_ok=True)
    return file_path
