"""Small Vulkan buffer allocation and host-visible upload helpers."""

from __future__ import annotations

from typing import Any


def _find_memory_type(backend: Any, type_filter: int, memory_flags: int) -> int:
    """Find a memory type supported by a buffer and containing all requested flags."""
    vk = backend._vk
    memory_properties = vk.vkGetPhysicalDeviceMemoryProperties(
        backend.physical_device
    )
    for index in range(memory_properties.memoryTypeCount):
        supported = bool(type_filter & (1 << index))
        available_flags = memory_properties.memoryTypes[index].propertyFlags
        if supported and (available_flags & memory_flags) == memory_flags:
            return index
    raise RuntimeError(
        "Anura could not find a compatible Vulkan memory type for the buffer."
    )


class Buffer:
    """Own a VkBuffer and its bound VkDeviceMemory allocation."""

    def __init__(self, backend: Any) -> None:
        self.vk = backend._vk
        self.device = backend.device
        self.handle = None
        self.memory = None
        self.size = 0

    @classmethod
    def create(
        cls,
        backend: Any,
        data: bytes,
        usage: int,
        memory_flags: int | None = None,
    ) -> Buffer:
        """Allocate a buffer and upload its initial bytes from host-visible memory."""
        if not data:
            raise ValueError("Anura cannot create a zero-sized buffer.")

        vk = backend._vk
        if memory_flags is None:
            memory_flags = (
                vk.VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT
                | vk.VK_MEMORY_PROPERTY_HOST_COHERENT_BIT
            )

        result = cls(backend)
        result.size = len(data)
        try:
            create_info = vk.VkBufferCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
                size=result.size,
                usage=usage,
                sharingMode=vk.VK_SHARING_MODE_EXCLUSIVE,
                queueFamilyIndexCount=0,
                pQueueFamilyIndices=None,
            )
            result.handle = vk.vkCreateBuffer(result.device, create_info, None)
            requirements = vk.vkGetBufferMemoryRequirements(
                result.device, result.handle
            )
            allocation_info = vk.VkMemoryAllocateInfo(
                sType=vk.VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
                allocationSize=requirements.size,
                memoryTypeIndex=_find_memory_type(
                    backend,
                    requirements.memoryTypeBits,
                    memory_flags,
                ),
            )
            result.memory = vk.vkAllocateMemory(
                result.device, allocation_info, None
            )
            vk.vkBindBufferMemory(
                result.device, result.handle, result.memory, 0
            )

            mapped_memory = vk.vkMapMemory(
                result.device,
                result.memory,
                0,
                result.size,
                0,
            )
            try:
                vk.ffi.memmove(mapped_memory, data, result.size)
            finally:
                vk.vkUnmapMemory(result.device, result.memory)
            return result
        except Exception:
            result.close()
            raise

    def close(self) -> None:
        """Destroy the buffer before freeing the memory bound to it."""
        if self.handle is not None:
            self.vk.vkDestroyBuffer(self.device, self.handle, None)
            self.handle = None
        if self.memory is not None:
            self.vk.vkFreeMemory(self.device, self.memory, None)
            self.memory = None
        self.size = 0
