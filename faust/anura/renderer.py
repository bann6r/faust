"""Minimal Vulkan instance bootstrap for Anura.

This is not a mesh renderer yet. It establishes the Vulkan instance that
future device, swapchain, pipeline, and mesh-rendering code will build on.
"""

from __future__ import annotations


class VulkanRenderer:
    def __init__(self, window, application_name: str = "Faust") -> None:
        import vulkan as vk

        self._vk = vk
        self.instance = None

        extensions = window.required_vulkan_extensions()
        app_info = vk.VkApplicationInfo(
            sType=vk.VK_STRUCTURE_TYPE_APPLICATION_INFO,
            pApplicationName=application_name,
            applicationVersion=vk.VK_MAKE_VERSION(0, 1, 0),
            pEngineName="Faust",
            engineVersion=vk.VK_MAKE_VERSION(0, 1, 0),
            apiVersion=vk.VK_API_VERSION_1_0,
        )
        create_info = vk.VkInstanceCreateInfo(
            sType=vk.VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
            pApplicationInfo=app_info,
            enabledExtensionCount=len(extensions),
            ppEnabledExtensionNames=extensions,
        )
        self.instance = vk.vkCreateInstance(create_info, None)

    def close(self) -> None:
        if self.instance is not None:
            self._vk.vkDestroyInstance(self.instance, None)
            self.instance = None

    def __enter__(self) -> VulkanRenderer:
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
