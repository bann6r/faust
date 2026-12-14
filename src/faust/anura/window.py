"""GLFW window management for Anura's Vulkan runtime."""

from __future__ import annotations


class Window:
    """Owns a GLFW window configured for Vulkan (no OpenGL context)."""

    def __init__(
        self,
        width: int = 1280,
        height: int = 720,
        title: str = "Faust",
    ) -> None:
        try:
            import glfw
        except ImportError as error:
            raise RuntimeError(
                "GLFW's Python package is missing. Install Faust with "
                "'python -m pip install -e .'."
            ) from error

        self._glfw = glfw
        self._initialized = False
        self.handle = None

        if width <= 0 or height <= 0:
            raise ValueError("Window dimensions must be greater than zero.")

        if not glfw.init():
            raise RuntimeError(
                "GLFW could not initialize. Check that a desktop display session is available."
            )

        self._initialized = True
        glfw.window_hint(glfw.CLIENT_API, glfw.NO_API)
        glfw.window_hint(glfw.VISIBLE, glfw.TRUE)
        self.handle = glfw.create_window(width, height, title, None, None)

        if not self.handle:
            self.close()
            raise RuntimeError("GLFW could not create the Faust window.")

        # Explicitly request that the desktop compositor show the window.
        # GLFW normally creates visible windows by default, but making this
        # explicit also makes the startup path easier to diagnose.
        glfw.show_window(self.handle)
        glfw.focus_window(self.handle)
        glfw.poll_events()

    @property
    def visible(self) -> bool:
        """Whether GLFW currently considers the window visible."""
        if self.handle is None:
            return False
        return bool(self._glfw.get_window_attrib(self.handle, self._glfw.VISIBLE))

    def poll_events(self) -> None:
        """Process pending window-system events."""
        self._glfw.poll_events()

    def should_close(self) -> bool:
        """Return whether the user has requested that the window close."""
        if self.handle is None:
            return True
        return bool(self._glfw.window_should_close(self.handle))

    def required_vulkan_extensions(self) -> list[str]:
        """Return the instance extensions GLFW requires for window presentation."""
        if self.handle is None:
            raise RuntimeError("The window is not initialized.")

        extensions = self._glfw.get_required_instance_extensions()
        if not extensions:
            raise RuntimeError(
                "GLFW could not find the Vulkan instance extensions for this display. "
                "Check the Vulkan loader, GPU driver, and display backend."
            )
        return list(extensions)

    def close(self) -> None:
        """Destroy the native window and release GLFW."""
        if self.handle is not None:
            self._glfw.destroy_window(self.handle)
            self.handle = None

        if self._initialized:
            self._glfw.terminate()
            self._initialized = False

    def __enter__(self) -> Window:
        if self.handle is None:
            raise RuntimeError("Cannot enter a window that failed to initialize.")
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
