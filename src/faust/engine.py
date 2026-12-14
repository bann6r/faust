"""Faust's main runtime loop."""

from __future__ import annotations

from time import perf_counter, sleep

from .anura import VulkanBackend, Window
from .config import EngineConfig


class Engine:
    """Coordinates the runtime and delegates graphics setup to Anura.

    The current runtime checkpoint opens a window and initializes Vulkan.
    Rendering and game systems are added in later milestones.
    """

    def __init__(self, config: EngineConfig | None = None) -> None:
        self.config = config if config is not None else EngineConfig()
        self._running = False
        self._elapsed_time = 0.0
        self._frame_count = 0

    @property
    def running(self) -> bool:
        """Whether the main loop is currently active."""
        return self._running

    @property
    def elapsed_time(self) -> float:
        """Total time spent inside the runtime loop, in seconds."""
        return self._elapsed_time

    @property
    def frame_count(self) -> int:
        """Number of loop iterations completed."""
        return self._frame_count

    def update(self, delta_time: float) -> None:
        """Advance engine systems by one frame.

        This is the extension point for input, scene, and game-system updates.
        Those systems are intentionally not part of the initial bootstrap.
        """
        self._elapsed_time += delta_time
        self._frame_count += 1

    def run(self) -> None:
        """Create the runtime resources and run until the window is closed."""
        if self._running:
            raise RuntimeError("The Faust engine is already running.")

        self._running = True
        try:
            print("[Faust] Creating window...")
            with Window(
                width=self.config.window_width,
                height=self.config.window_height,
                title=self.config.title,
            ) as window:
                print(f"[Faust] Window created (GLFW visible: {window.visible}).")
                with VulkanBackend(window, application_name=self.config.title):
                    print("[Faust] Vulkan instance initialized.")
                    print("[Faust] Runtime started. Close the Faust window to exit.")
                    self._run_loop(window)
        finally:
            self._running = False

    def _run_loop(self, window: Window) -> None:
        previous_frame = perf_counter()

        while not window.should_close():
            window.poll_events()

            current_frame = perf_counter()
            delta_time = current_frame - previous_frame
            previous_frame = current_frame

            self.update(delta_time)

            # There is no render workload yet, so avoid busy-spinning at full CPU.
            sleep(1.0 / 120.0)
