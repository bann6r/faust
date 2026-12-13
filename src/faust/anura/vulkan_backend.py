"""Vulkan instance bootstrap for Anura.

This establishes the Vulkan instance only. Physical-device selection, the
GLFW presentation surface, swapchain, and frame rendering are later steps.
"""

from __future__ import annotations

from .window import Window


class VulkanBackend:
    """Owns the Vulkan instance used by Anura."""

    def __init__(self, window: Window, application_name: str = "Faust") -> None:
        try:
            import vulkan as vk
        except ImportError as error:
            raise RuntimeError(
                "The Python Vulkan bindings are missing. Install Faust with "
                "'python -m pip install -e .'."
            ) from error

        self._vk = vk
        self.instance = None

        extensions = window.required_vulkan_extensions()
        application_info = vk.VkApplicationInfo(
            sType=vk.VK_STRUCTURE_TYPE_APPLICATION_INFO,
            pApplicationName=application_name,
            applicationVersion=vk.VK_MAKE_VERSION(0, 1, 0),
            pEngineName="Faust",
            engineVersion=vk.VK_MAKE_VERSION(0, 1, 0),
            apiVersion=vk.VK_API_VERSION_1_0,
        )
        create_info = vk.VkInstanceCreateInfo(
            sType=vk.VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
            pApplicationInfo=application_info,
            enabledExtensionCount=len(extensions),
            ppEnabledExtensionNames=extensions,
        )

        try:
            self.instance = vk.vkCreateInstance(create_info, None)
        except Exception as error:
            raise RuntimeError(f"Anura could not create a Vulkan instance: {error}") from error

    def close(self) -> None:
        """Release the Vulkan instance."""
        if self.instance is not None:
            self._vk.vkDestroyInstance(self.instance, None)
            self.instance = None

    def __enter__(self) -> VulkanBackend:
        if self.instance is None:
            raise RuntimeError("The Vulkan instance is not initialized.")
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
