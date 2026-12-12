"""GLFW window configured for Vulkan (no OpenGL context)."""

from __future__ import annotations


class Window:
    def __init__(self, width: int = 1280, height: int = 720, title: str = "Faust") -> None:
        import glfw

        if not glfw.init():
            raise RuntimeError("GLFW initialization failed")

        glfw.window_hint(glfw.CLIENT_API, glfw.NO_API)
        self._glfw = glfw
        self.handle = glfw.create_window(width, height, title, None, None)

        if not self.handle:
            glfw.terminate()
            raise RuntimeError("GLFW window creation failed")

    def poll_events(self) -> None:
        self._glfw.poll_events()

    def should_close(self) -> bool:
        return bool(self._glfw.window_should_close(self.handle))

    def required_vulkan_extensions(self) -> list[str]:
        extensions = self._glfw.get_required_instance_extensions()
        if not extensions:
            raise RuntimeError("GLFW could not provide Vulkan instance extensions")
        return list(extensions)

    def close(self) -> None:
        if self.handle is not None:
            self._glfw.destroy_window(self.handle)
            self.handle = None
            self._glfw.terminate()

    def __enter__(self) -> Window:
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
