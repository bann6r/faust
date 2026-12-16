"""Startup checks for Faust's runtime dependencies."""

from __future__ import annotations

import importlib
import shutil
import sys
from typing import Any


_VALIDATION_LAYER = "VK_LAYER_KHRONOS_validation"
_DEBUG_UTILS_EXTENSION = "VK_EXT_debug_utils"


def _decode_vulkan_name(vk: Any, value: Any) -> str:
    """Normalize a Vulkan fixed-size name field into a Python string."""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace").rstrip("\0")
    if isinstance(value, str):
        return value.rstrip("\0")

    ffi = getattr(vk, "ffi", None)
    if ffi is not None:
        try:
            return ffi.string(value).decode("utf-8", errors="replace").rstrip("\0")
        except (AttributeError, TypeError):
            pass
    return str(value).rstrip("\0")


def check_dependencies(debug: bool = False) -> list[str]:
    """Return actionable messages for runtime dependencies that are unavailable."""
    missing: list[str] = []
    vk = None

    try:
        vk = importlib.import_module("vulkan")
    except ImportError:
        missing.append(
            "vulkan (Python bindings)\n"
            "install: python -m pip install -e . (or pip install vulkan)"
        )
    except OSError:
        missing.append(
            "Vulkan loader (the Python bindings could not load libvulkan)\n"
            "check: vulkaninfo --summary\n"
            "install the Vulkan loader and your GPU's Vulkan driver/ICD package"
        )

    try:
        importlib.import_module("glfw")
    except (ImportError, OSError):
        missing.append(
            "glfw (Python bindings)\n"
            "install: python -m pip install -e . (or pip install glfw)"
        )

    if shutil.which("glslc") is None:
        missing.append(
            "glslc (shader compiler)\n"
            "On Arch Linux: sudo pacman -S shaderc"
        )

    if debug and vk is not None:
        try:
            available_layers = {
                _decode_vulkan_name(vk, layer.layerName)
                for layer in vk.vkEnumerateInstanceLayerProperties()
            }
            available_extensions = {
                _decode_vulkan_name(vk, extension.extensionName)
                for extension in vk.vkEnumerateInstanceExtensionProperties(None)
            }
        except Exception:
            missing.append(
                "Vulkan instance support (could not query layers/extensions)\n"
                "check: vulkaninfo --summary\n"
                "install or update the Vulkan loader and your GPU's Vulkan driver/ICD package"
            )
        else:
            if _VALIDATION_LAYER not in available_layers:
                missing.append(
                    f"{_VALIDATION_LAYER} (required by --debug)\n"
                    "On Arch Linux: sudo pacman -S vulkan-validation-layers\n"
                    "faust without --debug works without this layer"
                )
            if _DEBUG_UTILS_EXTENSION not in available_extensions:
                missing.append(
                    f"{_DEBUG_UTILS_EXTENSION} (required by --debug)\n"
                    "check: vulkaninfo --summary\n"
                    "update the Vulkan loader/driver to a version that provides this extension"
                )

    return missing


def run_preflight(debug: bool = False) -> int:
    """Print all missing dependencies and return a CLI exit status."""
    missing = check_dependencies(debug=debug)
    if not missing:
        return 0

    print("[Faust] Missing dependencies:", file=sys.stderr)
    for message in missing:
        lines = message.splitlines()
        print(f"  - {lines[0]}", file=sys.stderr)
        for line in lines[1:]:
            print(f"    {line}", file=sys.stderr)
    print(
        "[Faust] Install the missing items and run faust again.",
        file=sys.stderr,
    )
    return 1
