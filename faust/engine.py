"""Small core coordinator for Faust.

The engine deliberately delegates graphics to Anura and simulation to Capra.
"""

from __future__ import annotations

from typing import Optional

from .capra import World


class Engine:
    """Coordinates the core simulation systems."""

    def __init__(self, physics: Optional[World] = None) -> None:
        self.physics = physics if physics is not None else World()
        self.running = False

    def update(self, delta_time: float) -> None:
        """Advance the simulation by delta_time seconds."""
        self.physics.step(delta_time)

    def start(self) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False
