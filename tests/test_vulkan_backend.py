"""Tests for Anura's Vulkan instance debug configuration."""

from types import SimpleNamespace

import pytest

from faust.anura.vulkan_backend import VulkanBackend


class FakeVulkan:
    VK_STRUCTURE_TYPE_APPLICATION_INFO = 1
    VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO = 2
    VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT = 3
    VK_API_VERSION_1_0 = 1
    VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT = 0x100
    VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT = 0x1000
    VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT = 0x1
    VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT = 0x2
    VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT = 0x4
    VK_FALSE = 0

    def __init__(
        self,
        layer_names: list[bytes],
        extension_names: list[bytes] | None = None,
    ) -> None:
        self.layer_names = layer_names
        self.extension_names = (
            extension_names
            if extension_names is not None
            else [b"VK_EXT_debug_utils\0"]
        )
        self.instance_create_info = None
        self.debug_messenger_create_info = None
        self.destroyed: list[str] = []

    @staticmethod
    def VK_MAKE_VERSION(major: int, minor: int, patch: int) -> int:
        return (major << 22) | (minor << 12) | patch

    @staticmethod
    def VkApplicationInfo(**kwargs):
        return kwargs

    @staticmethod
    def VkInstanceCreateInfo(**kwargs):
        return kwargs

    @staticmethod
    def VkDebugUtilsMessengerCreateInfoEXT(**kwargs):
        return kwargs

    def vkEnumerateInstanceLayerProperties(self):
        return [
            SimpleNamespace(layerName=name)
            for name in self.layer_names
        ]

    def vkEnumerateInstanceExtensionProperties(self, layer_name):
        return [
            SimpleNamespace(extensionName=name)
            for name in self.extension_names
        ]

    def vkCreateInstance(self, create_info, allocator):
        self.instance_create_info = create_info
        return "fake-instance"

    def vkCreateDebugUtilsMessengerEXT(self, instance, create_info, allocator):
        self.debug_messenger_create_info = create_info
        return "fake-messenger"

    def vkDestroyDebugUtilsMessengerEXT(self, instance, messenger, allocator):
        self.destroyed.append("messenger")

    def vkDestroyInstance(self, instance, allocator):
        self.destroyed.append("instance")

    def vkGetInstanceProcAddr(self, instance, name):
        functions = {
            "vkDestroySurfaceKHR": lambda *args: None,
            "vkCreateDebugUtilsMessengerEXT": (
                self.vkCreateDebugUtilsMessengerEXT
            ),
            "vkDestroyDebugUtilsMessengerEXT": (
                self.vkDestroyDebugUtilsMessengerEXT
            ),
        }
        return functions[name]


class FakeWindow:
    @staticmethod
    def required_vulkan_extensions() -> list[str]:
        return ["VK_KHR_surface"]


def make_backend(
    debug: bool,
    layer_names: list[bytes],
    extension_names: list[bytes] | None = None,
) -> tuple[VulkanBackend, FakeVulkan]:
    backend = VulkanBackend.__new__(VulkanBackend)
    fake_vulkan = FakeVulkan(layer_names, extension_names)
    backend._vk = fake_vulkan
    backend._window = FakeWindow()
    backend.debug = debug
    backend._debug_callback = None
    backend._debug_messenger_create_info = None
    backend.debug_messenger = None
    backend._destroy_debug_messenger = None
    backend.instance = None
    backend.surface = None
    backend.device = None
    backend._destroy_surface = None
    return backend, fake_vulkan


def test_debug_mode_enables_validation_and_debug_utils() -> None:
    backend, vk = make_backend(
        debug=True,
        layer_names=[b"VK_LAYER_KHRONOS_validation\0"],
    )

    backend._create_instance("Faust")

    assert vk.instance_create_info["enabledLayerCount"] == 1
    assert vk.instance_create_info["ppEnabledLayerNames"] == [
        "VK_LAYER_KHRONOS_validation"
    ]
    assert (
        "VK_EXT_debug_utils"
        in vk.instance_create_info["ppEnabledExtensionNames"]
    )
    assert vk.instance_create_info["pNext"] is vk.debug_messenger_create_info
    assert backend.debug_messenger == "fake-messenger"
    assert backend._debug_callback is not None


def test_normal_mode_does_not_enable_validation_or_debug_utils() -> None:
    backend, vk = make_backend(debug=False, layer_names=[])

    backend._create_instance("Faust")

    assert vk.instance_create_info["enabledLayerCount"] == 0
    assert vk.instance_create_info["ppEnabledLayerNames"] is None
    assert vk.instance_create_info["pNext"] is None
    assert (
        "VK_EXT_debug_utils"
        not in vk.instance_create_info["ppEnabledExtensionNames"]
    )
    assert backend.debug_messenger is None


def test_debug_mode_explains_when_validation_layer_is_missing() -> None:
    backend, vk = make_backend(debug=True, layer_names=[])

    with pytest.raises(RuntimeError, match="VK_LAYER_KHRONOS_validation"):
        backend._create_instance("Faust")

    assert vk.instance_create_info is None


def test_debug_mode_explains_when_debug_utils_extension_is_missing() -> None:
    backend, vk = make_backend(
        debug=True,
        layer_names=[b"VK_LAYER_KHRONOS_validation\0"],
        extension_names=[],
    )

    with pytest.raises(RuntimeError, match="VK_EXT_debug_utils"):
        backend._create_instance("Faust")

    assert vk.instance_create_info is None


def test_debug_callback_writes_severity_prefixed_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    backend, _ = make_backend(
        debug=True,
        layer_names=[b"VK_LAYER_KHRONOS_validation\\0"],
    )
    backend._create_instance("Faust")
    backend._debug_callback(
        FakeVulkan.VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT,
        0,
        SimpleNamespace(pMessage=b"push constant size mismatch"),
        None,
    )

    assert "[VK][ERROR] push constant size mismatch" in capsys.readouterr().err


def test_close_destroys_debug_messenger_before_instance() -> None:
    backend, vk = make_backend(
        debug=True,
        layer_names=[b"VK_LAYER_KHRONOS_validation\0"],
    )
    backend._create_instance("Faust")

    backend.close()

    assert vk.destroyed == ["messenger", "instance"]
