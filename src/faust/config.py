"""Configuration shared by the Faust runtime."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EngineConfig:
    """Settings used when Faust creates its runtime window."""

    title: str = "Faust"
    window_width: int = 1280
    window_height: int = 720
    debug: bool = False

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("The window title cannot be empty.")
        if self.window_width <= 0:
            raise ValueError("The window width must be greater than zero.")
        if self.window_height <= 0:
            raise ValueError("The window height must be greater than zero.")
