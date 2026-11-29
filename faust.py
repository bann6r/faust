"""Public import shim for Faust game scripts.

The intended game-facing style is:
    from faust import anura, engine
"""

from importlib import import_module

engine = import_module("engine")
anura = import_module("engine.anura")

__all__ = ["engine", "anura"]
