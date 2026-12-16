"""Vulkan presentation backend for Anura.

Anura owns the Vulkan instance, surface, selected device, queues, swapchain,
and reusable per-frame synchronization/command resources.
"""

from __future__ import annotations

import sys
from typing import Any

from .window import Window


_VALIDATION_LAYER = "VK_LAYER_KHRONOS_validation"


def _decode_vulkan_name(value: Any) -> str:
    """Normalize a Vulkan fixed-size name field into a Python string."""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace").rstrip("\0")
    return str(value).rstrip("\0")


def _make_debug_callback(vk: Any) -> Any:
    """Build a callback that does not retain a VulkanBackend instance."""

    def callback(
        severity: int,
        message_types: int,
        callback_data: Any,
        user_data: Any,
    ) -> int:
        message = callback_data.pMessage
        if isinstance(message, bytes):
            message = message.decode("utf-8", errors="replace")
        elif not isinstance(message, str):
            message = vk.ffi.string(message).decode("utf-8", errors="replace")

        prefix = (
            "[VK][ERROR]"
            if severity & vk.VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT
            else "[VK][WARN]"
        )
        print(f"{prefix} {message}", file=sys.stderr)
        return vk.VK_FALSE

    return callback


class VulkanBackend:
    """Owns the Vulkan objects shared by Anura's renderers."""

    def __init__(
        self,
        window: Window,
        application_name: str = "Faust",
        debug: bool = False,
    ) -> None:
        try:
            import vulkan as vk
        except ImportError as error:
            raise RuntimeError(
                "The Python Vulkan bindings are missing. Install Faust with "
                "'python -m pip install -e .'."
            ) from error

        self._vk = vk
        self._window = window
        self.debug = debug
        self._debug_callback = None
        self._debug_messenger_create_info = None
        self.debug_messenger = None
        self._destroy_debug_messenger = None
        self.instance = None
        self.surface = None
        self.physical_device = None
        self.device = None
        self.graphics_queue = None
        self.present_queue = None
        self.swapchain = None
        self.swapchain_images: list[Any] = []
        self.command_pool = None
        self.command_buffer = None
        self.image_available = None
        self.render_finished = None
        self.graphics_queue_family = -1
        self.present_queue_family = -1
        self.extent = None
        self.surface_format = None

        self._destroy_surface = None
        self._create_swapchain = None
        self._destroy_swapchain = None
        self._get_swapchain_images = None
        self._acquire_next_image = None
        self._queue_present = None

        try:
            self._create_instance(application_name)
            self._create_surface()
            self._select_physical_device()
            self._create_logical_device()
            self._create_swapchain_resources()
            self._create_frame_resources()
        except Exception as error:
            self.close()
            if isinstance(error, RuntimeError):
                raise
            raise RuntimeError(f"Anura Vulkan initialization failed: {error}") from error

    def _create_instance(self, application_name: str) -> None:
        vk = self._vk
        extensions = list(self._window.required_vulkan_extensions())
        enabled_layers: list[str] = []
        debug_create_info = None

        if self.debug:
            available_layers = {
                _decode_vulkan_name(layer.layerName)
                for layer in vk.vkEnumerateInstanceLayerProperties()
            }
            if _VALIDATION_LAYER not in available_layers:
                raise RuntimeError(
                    "Vulkan debug mode was requested, but "
                    f"{_VALIDATION_LAYER} is not installed. Install the Vulkan "
                    "validation layers package for your system, or run Faust "
                    "without --debug."
                )

            available_extensions = {
                _decode_vulkan_name(extension.extensionName)
                for extension in vk.vkEnumerateInstanceExtensionProperties(None)
            }
            if "VK_EXT_debug_utils" not in available_extensions:
                raise RuntimeError(
                    "Vulkan debug mode was requested, but the "
                    "VK_EXT_debug_utils instance extension is unavailable."
                )

            enabled_layers.append(_VALIDATION_LAYER)
            if "VK_EXT_debug_utils" not in extensions:
                extensions.append("VK_EXT_debug_utils")
            self._debug_callback = _make_debug_callback(vk)
            debug_create_info = vk.VkDebugUtilsMessengerCreateInfoEXT(
                sType=vk.VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT,
                pNext=None,
                flags=0,
                messageSeverity=(
                    vk.VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT
                    | vk.VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT
                ),
                messageType=(
                    vk.VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT
                    | vk.VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT
                    | vk.VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT
                ),
                pfnUserCallback=self._debug_callback,
                pUserData=None,
            )
            # Keep the CFFI-backed callback structure alive for the messenger's lifetime.
            self._debug_messenger_create_info = debug_create_info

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
            pNext=debug_create_info,
            enabledExtensionCount=len(extensions),
            ppEnabledExtensionNames=extensions,
            enabledLayerCount=len(enabled_layers),
            # Vulkan requires a NULL layer-name pointer when the count is zero.
            ppEnabledLayerNames=enabled_layers or None,
        )
        self.instance = vk.vkCreateInstance(create_info, None)
        self._destroy_surface = vk.vkGetInstanceProcAddr(
            self.instance, "vkDestroySurfaceKHR"
        )

        if self.debug:
            create_debug_messenger = vk.vkGetInstanceProcAddr(
                self.instance, "vkCreateDebugUtilsMessengerEXT"
            )
            self._destroy_debug_messenger = vk.vkGetInstanceProcAddr(
                self.instance, "vkDestroyDebugUtilsMessengerEXT"
            )
            self.debug_messenger = create_debug_messenger(
                self.instance, self._debug_messenger_create_info, None
            )
            print(
                f"[Anura] Vulkan validation enabled: {_VALIDATION_LAYER} "
                "with VK_EXT_debug_utils."
            )

    def _create_surface(self) -> None:
        self.surface = self._window.create_vulkan_surface(self.instance, self._vk)

    def _select_physical_device(self) -> None:
        vk = self._vk
        get_surface_support = vk.vkGetInstanceProcAddr(
            self.instance, "vkGetPhysicalDeviceSurfaceSupportKHR"
        )
        candidates = []
        for physical_device in vk.vkEnumeratePhysicalDevices(self.instance):
            available_extensions = {
                extension.extensionName
                for extension in vk.vkEnumerateDeviceExtensionProperties(
                    physical_device, None
                )
            }
            if "VK_KHR_swapchain" not in available_extensions:
                continue

            queue_families = vk.vkGetPhysicalDeviceQueueFamilyProperties(
                physical_device
            )
            graphics_families = []
            present_families = []
            for index, family in enumerate(queue_families):
                if family.queueCount == 0:
                    continue
                if family.queueFlags & vk.VK_QUEUE_GRAPHICS_BIT:
                    graphics_families.append(index)
                if get_surface_support(physical_device, index, self.surface):
                    present_families.append(index)

            if not graphics_families or not present_families:
                continue

            shared_families = set(graphics_families) & set(present_families)
            if shared_families:
                graphics_index = present_index = min(shared_families)
            else:
                graphics_index = graphics_families[0]
                present_index = present_families[0]

            properties = vk.vkGetPhysicalDeviceProperties(physical_device)
            score = (
                100
                if properties.deviceType == vk.VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU
                else 0
            )
            candidates.append(
                (
                    score,
                    physical_device,
                    graphics_index,
                    present_index,
                    properties,
                )
            )

        if not candidates:
            raise RuntimeError(
                "No Vulkan GPU was found with graphics and presentation support "
                "and the VK_KHR_swapchain device extension."
            )

        candidates.sort(key=lambda candidate: candidate[0], reverse=True)
        (
            _,
            self.physical_device,
            self.graphics_queue_family,
            self.present_queue_family,
            properties,
        ) = candidates[0]
        device_name = _decode_vulkan_name(properties.deviceName)
        print(
            f"[Anura] Selected GPU: {device_name} "
            f"(graphics queue {self.graphics_queue_family}, "
            f"present queue {self.present_queue_family})."
        )

    def _create_logical_device(self) -> None:
        vk = self._vk
        family_indices = sorted(
            {self.graphics_queue_family, self.present_queue_family}
        )
        queue_infos = [
            vk.VkDeviceQueueCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
                queueFamilyIndex=index,
                queueCount=1,
                pQueuePriorities=[1.0],
            )
            for index in family_indices
        ]
        create_info = vk.VkDeviceCreateInfo(
            sType=vk.VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
            queueCreateInfoCount=len(queue_infos),
            pQueueCreateInfos=queue_infos,
            enabledExtensionCount=1,
            ppEnabledExtensionNames=["VK_KHR_swapchain"],
            pEnabledFeatures=vk.VkPhysicalDeviceFeatures(),
        )
        self.device = vk.vkCreateDevice(self.physical_device, create_info, None)
        self.graphics_queue = vk.vkGetDeviceQueue(
            self.device, self.graphics_queue_family, 0
        )
        self.present_queue = vk.vkGetDeviceQueue(
            self.device, self.present_queue_family, 0
        )
        self._create_swapchain = vk.vkGetDeviceProcAddr(
            self.device, "vkCreateSwapchainKHR"
        )
        self._destroy_swapchain = vk.vkGetDeviceProcAddr(
            self.device, "vkDestroySwapchainKHR"
        )
        self._get_swapchain_images = vk.vkGetDeviceProcAddr(
            self.device, "vkGetSwapchainImagesKHR"
        )
        self._acquire_next_image = vk.vkGetDeviceProcAddr(
            self.device, "vkAcquireNextImageKHR"
        )
        self._queue_present = vk.vkGetDeviceProcAddr(
            self.device, "vkQueuePresentKHR"
        )

    def _create_swapchain_resources(self) -> None:
        vk = self._vk
        get_capabilities = vk.vkGetInstanceProcAddr(
            self.instance, "vkGetPhysicalDeviceSurfaceCapabilitiesKHR"
        )
        get_formats = vk.vkGetInstanceProcAddr(
            self.instance, "vkGetPhysicalDeviceSurfaceFormatsKHR"
        )
        get_present_modes = vk.vkGetInstanceProcAddr(
            self.instance, "vkGetPhysicalDeviceSurfacePresentModesKHR"
        )
        capabilities = get_capabilities(self.physical_device, self.surface)
        formats = get_formats(self.physical_device, self.surface)
        present_modes = get_present_modes(self.physical_device, self.surface)
        if not formats or not present_modes:
            raise RuntimeError(
                "The Vulkan surface has no supported swapchain formats or present modes."
            )
        if not (
            capabilities.supportedUsageFlags & vk.VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT
        ):
            raise RuntimeError(
                "The Vulkan surface does not support color-attachment swapchain images."
            )

        preferred_formats = (
            vk.VK_FORMAT_B8G8R8A8_SRGB,
            vk.VK_FORMAT_R8G8B8A8_SRGB,
            vk.VK_FORMAT_B8G8R8A8_UNORM,
            vk.VK_FORMAT_R8G8B8A8_UNORM,
        )
        selected_format = next(
            (
                item
                for preferred in preferred_formats
                for item in formats
                if item.format == preferred
                and item.colorSpace == vk.VK_COLOR_SPACE_SRGB_NONLINEAR_KHR
            ),
            formats[0],
        )
        if len(formats) == 1 and formats[0].format == vk.VK_FORMAT_UNDEFINED:
            selected_format = vk.VkSurfaceFormatKHR(
                format=vk.VK_FORMAT_B8G8R8A8_UNORM,
                colorSpace=vk.VK_COLOR_SPACE_SRGB_NONLINEAR_KHR,
            )

        # Copy into an owned struct so we don't depend on the CFFI array's lifetime.
        surface_format = vk.VkSurfaceFormatKHR(
            format=int(selected_format.format),
            colorSpace=int(selected_format.colorSpace),
        )

        present_mode = (
            vk.VK_PRESENT_MODE_MAILBOX_KHR
            if vk.VK_PRESENT_MODE_MAILBOX_KHR in present_modes
            else vk.VK_PRESENT_MODE_FIFO_KHR
        )
        current_extent = capabilities.currentExtent
        if current_extent.width != 0xFFFFFFFF:
            extent = vk.VkExtent2D(
                width=current_extent.width,
                height=current_extent.height,
            )
        else:
            width, height = self._window.framebuffer_size
            extent = vk.VkExtent2D(
                width=max(
                    capabilities.minImageExtent.width,
                    min(capabilities.maxImageExtent.width, width),
                ),
                height=max(
                    capabilities.minImageExtent.height,
                    min(capabilities.maxImageExtent.height, height),
                ),
            )
        if extent.width == 0 or extent.height == 0:
            raise RuntimeError("The Faust window has a zero-sized framebuffer.")

        image_count = capabilities.minImageCount + 1
        if capabilities.maxImageCount > 0:
            image_count = min(image_count, capabilities.maxImageCount)
        alpha_options = (
            vk.VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR,
            vk.VK_COMPOSITE_ALPHA_PRE_MULTIPLIED_BIT_KHR,
            vk.VK_COMPOSITE_ALPHA_POST_MULTIPLIED_BIT_KHR,
            vk.VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR,
        )
        composite_alpha = next(
            option
            for option in alpha_options
            if capabilities.supportedCompositeAlpha & option
        )

        if self.graphics_queue_family == self.present_queue_family:
            sharing_mode = vk.VK_SHARING_MODE_EXCLUSIVE
            queue_indices = None
        else:
            sharing_mode = vk.VK_SHARING_MODE_CONCURRENT
            queue_indices = [
                self.graphics_queue_family,
                self.present_queue_family,
            ]

        create_info = vk.VkSwapchainCreateInfoKHR(
            sType=vk.VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR,
            surface=self.surface,
            minImageCount=image_count,
            imageFormat=surface_format.format,
            imageColorSpace=surface_format.colorSpace,
            imageExtent=extent,
            imageArrayLayers=1,
            imageUsage=vk.VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT,
            imageSharingMode=sharing_mode,
            queueFamilyIndexCount=len(queue_indices) if queue_indices else 0,
            pQueueFamilyIndices=queue_indices,
            preTransform=capabilities.currentTransform,
            compositeAlpha=composite_alpha,
            presentMode=present_mode,
            clipped=vk.VK_TRUE,
            oldSwapchain=vk.VK_NULL_HANDLE,
        )
        self.swapchain = self._create_swapchain(self.device, create_info, None)
        self.swapchain_images = list(
            self._get_swapchain_images(self.device, self.swapchain)
        )
        self.extent = extent
        self.surface_format = surface_format
        print(
            f"[Anura] Swapchain created: {extent.width}x{extent.height}, "
            f"{len(self.swapchain_images)} images."
        )

    def recreate_swapchain(self) -> None:
        """Wait for rendering to finish, then replace the presentation swapchain."""
        self._vk.vkDeviceWaitIdle(self.device)
        if self.swapchain is not None:
            self._destroy_swapchain(self.device, self.swapchain, None)
        self.swapchain_images.clear()
        self.swapchain = None
        self._create_swapchain_resources()

    def _create_frame_resources(self) -> None:
        vk = self._vk
        pool_info = vk.VkCommandPoolCreateInfo(
            sType=vk.VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,
            flags=vk.VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,
            queueFamilyIndex=self.graphics_queue_family,
        )
        self.command_pool = vk.vkCreateCommandPool(self.device, pool_info, None)
        allocation_info = vk.VkCommandBufferAllocateInfo(
            sType=vk.VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
            commandPool=self.command_pool,
            level=vk.VK_COMMAND_BUFFER_LEVEL_PRIMARY,
            commandBufferCount=1,
        )
        self.command_buffer = vk.vkAllocateCommandBuffers(
            self.device, allocation_info
        )[0]
        semaphore_info = vk.VkSemaphoreCreateInfo(
            sType=vk.VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO
        )
        self.image_available = vk.vkCreateSemaphore(
            self.device, semaphore_info, None
        )
        self.render_finished = vk.vkCreateSemaphore(
            self.device, semaphore_info, None
        )

    def close(self) -> None:
        """Wait for the GPU and destroy backend resources in dependency order."""
        vk = self._vk
        if self.device is not None:
            try:
                vk.vkDeviceWaitIdle(self.device)
            except Exception:
                pass
            for semaphore_name in ("image_available", "render_finished"):
                semaphore = getattr(self, semaphore_name)
                if semaphore is not None:
                    vk.vkDestroySemaphore(self.device, semaphore, None)
                    setattr(self, semaphore_name, None)
            if self.command_pool is not None:
                vk.vkDestroyCommandPool(self.device, self.command_pool, None)
                self.command_pool = None
            if self.swapchain is not None and self._destroy_swapchain is not None:
                self._destroy_swapchain(self.device, self.swapchain, None)
                self.swapchain = None
            vk.vkDestroyDevice(self.device, None)
            self.device = None

        if self.surface is not None and self.instance is not None:
            if self._destroy_surface is not None:
                self._destroy_surface(self.instance, self.surface, None)
            self.surface = None
        if self.debug_messenger is not None and self.instance is not None:
            if self._destroy_debug_messenger is not None:
                self._destroy_debug_messenger(
                    self.instance, self.debug_messenger, None
                )
            self.debug_messenger = None

        if self.instance is not None:
            vk.vkDestroyInstance(self.instance, None)
            self.instance = None

        self._debug_messenger_create_info = None
        self._debug_callback = None

    def __enter__(self) -> VulkanBackend:
        if self.instance is None or self.swapchain is None:
            raise RuntimeError("Anura's Vulkan backend is not fully initialized.")
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
