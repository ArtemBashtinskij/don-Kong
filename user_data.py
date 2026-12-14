"""Постоянные файлы игры вне временной папки однофайловой сборки."""
import os
from pathlib import Path
import sys


def data_dir(module_file: str) -> Path:
    if getattr(sys, "frozen", False):
        return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "DonKong"
    return Path(module_file).resolve().parent
