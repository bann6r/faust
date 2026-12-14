"""GLFW window management for Anura's Vulkan runtime."""

from __future__ import annotations

import ctypes
from typing import Any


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
        self._cursor_captured = False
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

        glfw.show_window(self.handle)
        glfw.focus_window(self.handle)
        glfw.poll_events()

    @property
    def visible(self) -> bool:
        """Whether GLFW currently considers the window visible."""
        if self.handle is None:
            return False
        return bool(self._glfw.get_window_attrib(self.handle, self._glfw.VISIBLE))

    @property
    def framebuffer_size(self) -> tuple[int, int]:
        """Return the framebuffer size in pixels."""
        if self.handle is None:
            return 0, 0
        width, height = self._glfw.get_framebuffer_size(self.handle)
        return int(width), int(height)

    def poll_events(self) -> None:
        """Process pending window-system events."""
        self._glfw.poll_events()

    def should_close(self) -> bool:
        """Return whether the user has requested that the window close."""
        if self.handle is None:
            return True
        return bool(self._glfw.window_should_close(self.handle))

    def key_down(self, key: str) -> bool:
        """Return whether a named GLFW keyboard key is currently pressed."""
        if self.handle is None:
            return False
        key_code = getattr(self._glfw, f"KEY_{key.strip().upper()}", None)
        if key_code is None:
            raise ValueError(f"Unknown GLFW key name: {key!r}")
        return self._glfw.get_key(self.handle, key_code) == self._glfw.PRESS

    def mouse_button_down(self, button: str) -> bool:
        """Return whether a named mouse button is currently pressed."""
        if self.handle is None:
            return False
        button_codes = {
            "left": self._glfw.MOUSE_BUTTON_LEFT,
            "right": self._glfw.MOUSE_BUTTON_RIGHT,
            "middle": self._glfw.MOUSE_BUTTON_MIDDLE,
        }
        try:
            button_code = button_codes[button.strip().lower()]
        except KeyError as error:
            raise ValueError(f"Unknown mouse button name: {button!r}") from error
        return self._glfw.get_mouse_button(self.handle, button_code) == self._glfw.PRESS

    @property
    def cursor_position(self) -> tuple[float, float]:
        """Return the cursor position in window coordinates."""
        if self.handle is None:
            return 0.0, 0.0
        x, y = self._glfw.get_cursor_pos(self.handle)
        return float(x), float(y)

    def set_cursor_captured(self, captured: bool) -> None:
        """Capture the cursor for relative mouse-look input."""
        if self.handle is None or captured == self._cursor_captured:
            return
        mode = self._glfw.CURSOR_DISABLED if captured else self._glfw.CURSOR_NORMAL
        self._glfw.set_input_mode(self.handle, self._glfw.CURSOR, mode)
        self._cursor_captured = captured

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

    def create_vulkan_surface(self, instance: Any, vk: Any) -> Any:
        """Create a VkSurfaceKHR using GLFW's native C API.

        pyGLFW currently does not expose glfwCreateWindowSurface as a Python
        wrapper, so Anura calls the exported GLFW function through ctypes.
        The Vulkan handle itself is allocated with the Vulkan binding's CFFI.
        """
        if self.handle is None:
            raise RuntimeError("Cannot create a Vulkan surface without a window.")

        library = getattr(self._glfw, "_glfw", None)
        create_surface = getattr(library, "glfwCreateWindowSurface", None)
        if create_surface is None:
            raise RuntimeError(
                "The loaded GLFW library does not export glfwCreateWindowSurface. "
                "Install a GLFW build with Vulkan support."
            )

        surface_pointer = vk.ffi.new("VkSurfaceKHR *")
        instance_address = int(vk.ffi.cast("uintptr_t", instance))
        surface_address = int(vk.ffi.cast("uintptr_t", surface_pointer))

        create_surface.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
        ]
        create_surface.restype = ctypes.c_int

        result = create_surface(
            ctypes.c_void_p(instance_address),
            ctypes.cast(self.handle, ctypes.c_void_p),
            None,
            ctypes.c_void_p(surface_address),
        )
        if result != vk.VK_SUCCESS:
            raise RuntimeError(
                f"GLFW could not create the Vulkan window surface (VkResult {result})."
            )

        return surface_pointer[0]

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
