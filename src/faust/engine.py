"""Faust's main runtime loop."""

from __future__ import annotations

from time import perf_counter, sleep

from .anura import Camera, CameraController, CubeRenderer, VulkanBackend, Window
from .config import EngineConfig


RESIZE_DEBOUNCE_SECONDS = 0.1


class Engine:
    """Coordinates the runtime and delegates graphics setup to Anura."""

    def __init__(self, config: EngineConfig | None = None) -> None:
        self.config = config if config is not None else EngineConfig()
        self._running = False
        self._elapsed_time = 0.0
        self._frame_count = 0
        self.camera = Camera()
        self.camera_controller = CameraController()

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
        """Advance engine systems by one frame."""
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
                with VulkanBackend(
                    window,
                    application_name=self.config.title,
                    debug=self.config.debug,
                ) as backend:
                    print("[Faust] Vulkan surface and swapchain initialized.")
                    with CubeRenderer(backend, self.camera) as renderer:
                        print("[Faust] Cube and ground-plane pipeline initialized.")
                        print(
                            "[Faust] Controls: WASD move, Space/Left Shift rise and fall, "
                            "hold Right Mouse and move to look around."
                        )
                        print("[Faust] Runtime started. Close the Faust window to exit.")
                        self._run_loop(window, renderer)
        finally:
            self._running = False

    def _run_loop(self, window: Window, renderer: CubeRenderer) -> None:
        previous_frame = perf_counter()
        pending_size: tuple[int, int] | None = None
        pending_since: float | None = None
        while not window.should_close():
            window.poll_events()
            width, height = window.framebuffer_size
            if width == 0 or height == 0:
                previous_frame = perf_counter()
                sleep(1.0 / 120.0)
                continue

            now = perf_counter()
            target_size = (width, height)
            renderer_size = (renderer.extent.width, renderer.extent.height)
            if target_size != renderer_size:
                if target_size != pending_size:
                    pending_size = target_size
                    pending_since = now
                elif (
                    pending_since is not None
                    and now - pending_since >= RESIZE_DEBOUNCE_SECONDS
                ):
                    renderer.recreate_swapchain()
                    pending_size = None
                    pending_since = None
            else:
                pending_size = None
                pending_since = None

            current_frame = perf_counter()
            delta_time = current_frame - previous_frame
            previous_frame = current_frame
            self.update(delta_time)
            self.camera_controller.update(window, self.camera, delta_time)
            renderer.render_frame(self._elapsed_time)
            sleep(1.0 / 120.0)
