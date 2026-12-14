"""Tests for Anura's Vulkan instance debug configuration."""

from types import SimpleNamespace

import pytest

from faust.anura.vulkan_backend import VulkanBackend


class FakeVulkan:
    VK_STRUCTURE_TYPE_APPLICATION_INFO = 1
    VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO = 2
    VK_API_VERSION_1_0 = 1

    def __init__(self, layer_names: list[bytes]) -> None:
        self.layer_names = layer_names
        self.instance_create_info = None

    @staticmethod
    def VK_MAKE_VERSION(major: int, minor: int, patch: int) -> int:
        return (major << 22) | (minor << 12) | patch

    @staticmethod
    def VkApplicationInfo(**kwargs):
        return kwargs

    @staticmethod
    def VkInstanceCreateInfo(**kwargs):
        return kwargs

    def vkEnumerateInstanceLayerProperties(self):
        return [
            SimpleNamespace(layerName=name)
            for name in self.layer_names
        ]

    def vkCreateInstance(self, create_info, allocator):
        self.instance_create_info = create_info
        return "fake-instance"

    @staticmethod
    def vkGetInstanceProcAddr(instance, name):
        return lambda *args: None


class FakeWindow:
    @staticmethod
    def required_vulkan_extensions() -> list[str]:
        return ["VK_KHR_surface"]


def make_backend(debug: bool, layer_names: list[bytes]) -> tuple[VulkanBackend, FakeVulkan]:
    backend = VulkanBackend.__new__(VulkanBackend)
    fake_vulkan = FakeVulkan(layer_names)
    backend._vk = fake_vulkan
    backend._window = FakeWindow()
    backend.debug = debug
    backend.instance = None
    backend._destroy_surface = None
    return backend, fake_vulkan


def test_debug_mode_enables_khronos_validation_layer() -> None:
    backend, vk = make_backend(
        debug=True,
        layer_names=[b"VK_LAYER_KHRONOS_validation\0"],
    )

    backend._create_instance("Faust")

    assert vk.instance_create_info["enabledLayerCount"] == 1
    assert vk.instance_create_info["ppEnabledLayerNames"] == [
        "VK_LAYER_KHRONOS_validation"
    ]


def test_normal_mode_does_not_enable_validation_layers() -> None:
    backend, vk = make_backend(debug=False, layer_names=[])

    backend._create_instance("Faust")

    assert vk.instance_create_info["enabledLayerCount"] == 0
    assert vk.instance_create_info["ppEnabledLayerNames"] is None


def test_debug_mode_explains_when_validation_layer_is_missing() -> None:
    backend, vk = make_backend(debug=True, layer_names=[])

    with pytest.raises(RuntimeError, match="VK_LAYER_KHRONOS_validation"):
        backend._create_instance("Faust")

    assert vk.instance_create_info is None
