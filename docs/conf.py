"""Sphinx configuration for Don Kong."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

project = "Don Kong: Шляпная лихорадка"
author = "Don Kong contributors"
release = "0.2.0"
language = "ru"
extensions = ["sphinx.ext.autodoc", "sphinx.ext.napoleon"]
autodoc_mock_imports = ["pygame"]
html_theme = "alabaster"
exclude_patterns = ["_build"]
