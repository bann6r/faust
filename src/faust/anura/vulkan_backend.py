"""Vulkan presentation backend for Anura.

The first renderer milestone presents a solid clear color. It intentionally
uses transfer commands rather than a graphics pipeline; the first triangle
will introduce render passes and shaders as a separate milestone.
"""

from __future__ import annotations

from typing import Any

from .window import Window


class VulkanBackend:
    """Owns Anura's Vulkan instance, surface, device, and swapchain."""

    def __init__(self, window: Window, application_name: str = "Faust") -> None:
        try:
            import vulkan as vk
        except ImportError as error:
            raise RuntimeError(
                "The Python Vulkan bindings are missing. Install Faust with "
                "'python -m pip install -e .'."
            ) from error

        self._vk = vk
        self._window = window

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
        extensions = self._window.required_vulkan_extensions()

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
        self.instance = vk.vkCreateInstance(create_info, None)
        self._destroy_surface = vk.vkGetInstanceProcAddr(
            self.instance, "vkDestroySurfaceKHR"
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
            score = 100 if properties.deviceType == vk.VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU else 0
            candidates.append((score, physical_device, graphics_index, present_index, properties))

        if not candidates:
            raise RuntimeError(
                "No Vulkan GPU was found with both graphics and presentation support "
                "and the VK_KHR_swapchain device extension."
            )

        candidates.sort(key=lambda candidate: candidate[0], reverse=True)
        _, self.physical_device, self.graphics_queue_family, self.present_queue_family, properties = candidates[0]

        device_name = properties.deviceName
        if isinstance(device_name, bytes):
            device_name = device_name.decode("utf-8", errors="replace").rstrip("\0")
        print(
            f"[Anura] Selected GPU: {device_name} "
            f"(graphics queue {self.graphics_queue_family}, "
            f"present queue {self.present_queue_family})."
        )

    def _create_logical_device(self) -> None:
        vk = self._vk
        queue_family_indices = sorted(
            {self.graphics_queue_family, self.present_queue_family}
        )
        queue_create_infos = [
            vk.VkDeviceQueueCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
                queueFamilyIndex=index,
                queueCount=1,
                pQueuePriorities=[1.0],
            )
            for index in queue_family_indices
        ]
        create_info = vk.VkDeviceCreateInfo(
            sType=vk.VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
            queueCreateInfoCount=len(queue_create_infos),
            pQueueCreateInfos=queue_create_infos,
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
            raise RuntimeError("The Vulkan surface has no supported swapchain formats or present modes.")

        if not (capabilities.supportedUsageFlags & vk.VK_IMAGE_USAGE_TRANSFER_DST_BIT):
            raise RuntimeError(
                "This Vulkan surface does not support transfer-destination swapchain images; "
                "Anura's clear-only presentation path cannot run on it yet."
            )

        preferred_formats = (
            vk.VK_FORMAT_B8G8R8A8_SRGB,
            vk.VK_FORMAT_R8G8B8A8_SRGB,
            vk.VK_FORMAT_B8G8R8A8_UNORM,
            vk.VK_FORMAT_R8G8B8A8_UNORM,
        )
        surface_format = next(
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
            surface_format = vk.VkSurfaceFormatKHR(
                format=vk.VK_FORMAT_B8G8R8A8_UNORM,
                colorSpace=vk.VK_COLOR_SPACE_SRGB_NONLINEAR_KHR,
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

        composite_alpha_options = (
            vk.VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR,
            vk.VK_COMPOSITE_ALPHA_PRE_MULTIPLIED_BIT_KHR,
            vk.VK_COMPOSITE_ALPHA_POST_MULTIPLIED_BIT_KHR,
            vk.VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR,
        )
        composite_alpha = next(
            option
            for option in composite_alpha_options
            if capabilities.supportedCompositeAlpha & option
        )

        if self.graphics_queue_family == self.present_queue_family:
            sharing_mode = vk.VK_SHARING_MODE_EXCLUSIVE
            family_indices = None
        else:
            sharing_mode = vk.VK_SHARING_MODE_CONCURRENT
            family_indices = [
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
            imageUsage=vk.VK_IMAGE_USAGE_TRANSFER_DST_BIT,
            imageSharingMode=sharing_mode,
            queueFamilyIndexCount=len(family_indices) if family_indices else 0,
            pQueueFamilyIndices=family_indices,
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

    def render_frame(self) -> None:
        """Clear the acquired swapchain image and present it to the window."""
        if self.swapchain is None or self.device is None:
            raise RuntimeError("Anura's Vulkan presentation resources are not initialized.")

        vk = self._vk
        image_index = self._acquire_next_image(
            self.device,
            self.swapchain,
            vk.UINT64_MAX,
            self.image_available,
            vk.VK_NULL_HANDLE,
        )
        image = self.swapchain_images[image_index]

        vk.vkResetCommandBuffer(self.command_buffer, 0)
        begin_info = vk.VkCommandBufferBeginInfo(
            sType=vk.VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
            flags=vk.VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT,
        )
        vk.vkBeginCommandBuffer(self.command_buffer, begin_info)

        subresource_range = vk.VkImageSubresourceRange(
            aspectMask=vk.VK_IMAGE_ASPECT_COLOR_BIT,
            baseMipLevel=0,
            levelCount=1,
            baseArrayLayer=0,
            layerCount=1,
        )
        to_transfer = vk.VkImageMemoryBarrier(
            sType=vk.VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,
            srcAccessMask=0,
            dstAccessMask=vk.VK_ACCESS_TRANSFER_WRITE_BIT,
            oldLayout=vk.VK_IMAGE_LAYOUT_UNDEFINED,
            newLayout=vk.VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
            srcQueueFamilyIndex=vk.VK_QUEUE_FAMILY_IGNORED,
            dstQueueFamilyIndex=vk.VK_QUEUE_FAMILY_IGNORED,
            image=image,
            subresourceRange=subresource_range,
        )
        vk.vkCmdPipelineBarrier(
            self.command_buffer,
            vk.VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,
            vk.VK_PIPELINE_STAGE_TRANSFER_BIT,
            0,
            0,
            None,
            0,
            None,
            1,
            [to_transfer],
        )

        clear_value = vk.VkClearColorValue(
            float32=[0.055, 0.075, 0.11, 1.0]
        )
        vk.vkCmdClearColorImage(
            self.command_buffer,
            image,
            vk.VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
            clear_value,
            1,
            [subresource_range],
        )

        to_present = vk.VkImageMemoryBarrier(
            sType=vk.VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,
            srcAccessMask=vk.VK_ACCESS_TRANSFER_WRITE_BIT,
            dstAccessMask=0,
            oldLayout=vk.VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
            newLayout=vk.VK_IMAGE_LAYOUT_PRESENT_SRC_KHR,
            srcQueueFamilyIndex=vk.VK_QUEUE_FAMILY_IGNORED,
            dstQueueFamilyIndex=vk.VK_QUEUE_FAMILY_IGNORED,
            image=image,
            subresourceRange=subresource_range,
        )
        vk.vkCmdPipelineBarrier(
            self.command_buffer,
            vk.VK_PIPELINE_STAGE_TRANSFER_BIT,
            vk.VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,
            0,
            0,
            None,
            0,
            None,
            1,
            [to_present],
        )
        vk.vkEndCommandBuffer(self.command_buffer)

        submit_info = vk.VkSubmitInfo(
            sType=vk.VK_STRUCTURE_TYPE_SUBMIT_INFO,
            waitSemaphoreCount=1,
            pWaitSemaphores=[self.image_available],
            pWaitDstStageMask=[vk.VK_PIPELINE_STAGE_TRANSFER_BIT],
            commandBufferCount=1,
            pCommandBuffers=[self.command_buffer],
            signalSemaphoreCount=1,
            pSignalSemaphores=[self.render_finished],
        )
        vk.vkQueueSubmit(
            self.graphics_queue,
            1,
            [submit_info],
            vk.VK_NULL_HANDLE,
        )

        present_info = vk.VkPresentInfoKHR(
            sType=vk.VK_STRUCTURE_TYPE_PRESENT_INFO_KHR,
            waitSemaphoreCount=1,
            pWaitSemaphores=[self.render_finished],
            swapchainCount=1,
            pSwapchains=[self.swapchain],
            pImageIndices=[image_index],
            pResults=None,
        )
        self._queue_present(self.present_queue, present_info)

        # One frame in flight for this first milestone. Waiting here makes the
        # single command buffer and semaphore pair safe to reuse next frame.
        vk.vkQueueWaitIdle(self.present_queue)

    def close(self) -> None:
        """Wait for the GPU and destroy resources in Vulkan dependency order."""
        vk = self._vk

        if self.device is not None:
            try:
                vk.vkDeviceWaitIdle(self.device)
            except Exception:
                pass

            if self.image_available is not None:
                try:
                    vk.vkDestroySemaphore(self.device, self.image_available, None)
                except Exception:
                    pass
                self.image_available = None

            if self.render_finished is not None:
                try:
                    vk.vkDestroySemaphore(self.device, self.render_finished, None)
                except Exception:
                    pass
                self.render_finished = None

            if self.command_pool is not None:
                try:
                    vk.vkDestroyCommandPool(self.device, self.command_pool, None)
                except Exception:
                    pass
                self.command_pool = None

            if self.swapchain is not None and self._destroy_swapchain is not None:
                try:
                    self._destroy_swapchain(self.device, self.swapchain, None)
                except Exception:
                    pass
                self.swapchain = None

            try:
                vk.vkDestroyDevice(self.device, None)
            finally:
                self.device = None

        if self.surface is not None and self.instance is not None:
            if self._destroy_surface is not None:
                try:
                    self._destroy_surface(self.instance, self.surface, None)
                except Exception:
                    pass
            self.surface = None

        if self.instance is not None:
            try:
                vk.vkDestroyInstance(self.instance, None)
            finally:
                self.instance = None

    def __enter__(self) -> VulkanBackend:
        if self.instance is None or self.swapchain is None:
            raise RuntimeError("Anura's Vulkan backend is not fully initialized.")
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
