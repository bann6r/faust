"""Tests for Faust's runtime configuration."""

import pytest

from faust.config import EngineConfig


def test_default_engine_config() -> None:
    config = EngineConfig()

    assert config.title == "Faust"
    assert config.window_width == 1280
    assert config.window_height == 720
    assert config.debug is False


def test_engine_config_can_enable_debug_mode() -> None:
    config = EngineConfig(debug=True)

    assert config.debug is True


@pytest.mark.parametrize("width", [0, -1])
def test_engine_config_rejects_invalid_width(width: int) -> None:
    with pytest.raises(ValueError, match="width"):
        EngineConfig(window_width=width)


@pytest.mark.parametrize("height", [0, -1])
def test_engine_config_rejects_invalid_height(height: int) -> None:
    with pytest.raises(ValueError, match="height"):
        EngineConfig(window_height=height)


def test_engine_config_rejects_blank_title() -> None:
    with pytest.raises(ValueError, match="title"):
        EngineConfig(title="   ")
