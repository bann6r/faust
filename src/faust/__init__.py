"""Faust: a Linux-first 3D game engine written in Python."""

from .config import EngineConfig
from .engine import Engine

__version__ = "0.1.0"

__all__ = ["Engine", "EngineConfig", "__version__"]
