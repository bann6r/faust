"""Tests for Faust's startup dependency checks."""

from types import SimpleNamespace

import faust.preflight as preflight


class FakeVulkan:
    def __init__(
        self,
        layer_names: list[bytes] | None = None,
        extension_names: list[bytes] | None = None,
    ) -> None:
        self.layer_names = layer_names or []
        self.extension_names = extension_names or []

    def vkEnumerateInstanceLayerProperties(self):
        return [
            SimpleNamespace(layerName=name)
            for name in self.layer_names
        ]

    def vkEnumerateInstanceExtensionProperties(self, layer_name):
        assert layer_name is None
        return [
            SimpleNamespace(extensionName=name)
            for name in self.extension_names
        ]


def install_fake_dependencies(
    monkeypatch,
    *,
    missing_imports: set[str] | None = None,
    glslc_path: str | None = "/usr/bin/glslc",
    layer_names: list[bytes] | None = None,
    extension_names: list[bytes] | None = None,
) -> None:
    missing_imports = missing_imports or set()
    fake_vulkan = FakeVulkan(layer_names, extension_names)

    def fake_import_module(name: str):
        if name in missing_imports:
            raise ModuleNotFoundError(name)
        if name == "vulkan":
            return fake_vulkan
        if name == "glfw":
            return SimpleNamespace()
        raise AssertionError(f"Unexpected import: {name}")

    monkeypatch.setattr(preflight.importlib, "import_module", fake_import_module)
    monkeypatch.setattr(
        preflight.shutil,
        "which",
        lambda name: glslc_path if name == "glslc" else None,
    )


def test_all_runtime_dependencies_present_returns_no_messages(monkeypatch) -> None:
    install_fake_dependencies(
        monkeypatch,
        layer_names=[b"VK_LAYER_KHRONOS_validation\0"],
        extension_names=[b"VK_EXT_debug_utils\0"],
    )

    assert preflight.check_dependencies(debug=True) == []


def test_missing_glslc_includes_arch_install_command(monkeypatch) -> None:
    install_fake_dependencies(monkeypatch, glslc_path=None)

    missing = preflight.check_dependencies()

    assert len(missing) == 1
    assert "glslc" in missing[0]
    assert "sudo pacman -S shaderc" in missing[0]


def test_debug_mode_reports_missing_validation_layer(monkeypatch) -> None:
    install_fake_dependencies(
        monkeypatch,
        layer_names=[],
        extension_names=[b"VK_EXT_debug_utils\0"],
    )

    missing = preflight.check_dependencies(debug=True)

    assert any("VK_LAYER_KHRONOS_validation" in item for item in missing)
    assert any("vulkan-validation-layers" in item for item in missing)
    assert any("without --debug" in item for item in missing)


def test_normal_mode_does_not_require_validation_layer(monkeypatch) -> None:
    install_fake_dependencies(
        monkeypatch,
        layer_names=[],
        extension_names=[],
    )

    assert preflight.check_dependencies(debug=False) == []


def test_multiple_missing_dependencies_are_returned_together(monkeypatch) -> None:
    install_fake_dependencies(
        monkeypatch,
        missing_imports={"glfw"},
        glslc_path=None,
        layer_names=[],
        extension_names=[b"VK_EXT_debug_utils\0"],
    )

    missing = preflight.check_dependencies(debug=True)
    combined = "\n".join(missing)

    assert len(missing) == 3
    assert "glfw" in combined
    assert "glslc" in combined
    assert "VK_LAYER_KHRONOS_validation" in combined


def test_missing_dependencies_are_printed_and_return_exit_code_one(
    monkeypatch,
    capsys,
) -> None:
    install_fake_dependencies(monkeypatch, glslc_path=None)

    result = preflight.run_preflight()

    captured = capsys.readouterr()
    assert result == 1
    assert "[Faust] Missing dependencies:" in captured.err
    assert "sudo pacman -S shaderc" in captured.err
    assert "run faust again" in captured.err


def test_successful_preflight_is_quiet(monkeypatch, capsys) -> None:
    install_fake_dependencies(monkeypatch)

    result = preflight.run_preflight()

    assert result == 0
    assert capsys.readouterr().err == ""



def test_missing_python_bindings_include_install_commands(monkeypatch) -> None:
    install_fake_dependencies(
        monkeypatch,
        missing_imports={"vulkan", "glfw"},
    )

    missing = preflight.check_dependencies()
    combined = "\\n".join(missing)

    assert len(missing) == 2
    assert "vulkan" in combined
    assert "glfw" in combined
    assert "python -m pip install -e ." in combined


def test_cli_exits_before_importing_engine_when_preflight_fails(monkeypatch) -> None:
    from faust import __main__ as cli

    monkeypatch.setattr(cli, "run_preflight", lambda debug: 1)

    assert cli.main([]) == 1
