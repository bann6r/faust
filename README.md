# Faust

Faust is a Linux-first 3D game engine written in Python.

Anura is Faust's renderer subsystem. It owns the window and graphics backend so the rest of the engine does not need to depend on Vulkan details.

## Current checkpoint

The runtime creates a GLFW window, creates a Vulkan window surface, selects a graphics/presentation device, builds a swapchain, and presents a solid clear color. This is the first visible-frame milestone; meshes, shaders, and scene rendering come later.

On Wayland, the compositor maps the window after Anura presents its first swapchain image. This is normal Wayland behavior for Vulkan windows.

## Requirements

- Python 3.11+
- A working Vulkan loader and GPU driver
- GLFW with Vulkan support
- GLFW's system dependencies

On Arch Linux, the Vulkan loader and diagnostic tools can be installed with:

```bash
sudo pacman -S vulkan-icd-loader vulkan-tools
```

Make sure the Vulkan driver/ICD for your GPU is installed too. You can check whether the system sees Vulkan with `vulkaninfo --summary`.

## Install

```bash
git clone https://github.com/bann6r/faust.git
cd faust

python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Run

```bash
faust
```

Or run the package directly:

```bash
python -m faust
```

Close the window to exit.

## Development

Run the tests with:

```bash
pytest
```

## Planned build path

1. Window, Vulkan surface, swapchain, and first clear-color frame.
2. First triangle using a graphics pipeline and shaders.
3. A cube and camera.
4. Use those pieces to build the first small Pong test game.
5. Grow the PySide6 editor around the working runtime.

The engine is being built in small, testable pieces. A milestone is only marked complete when its code exists and has been checked.
