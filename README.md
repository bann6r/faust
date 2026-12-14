# Faust

Faust is a Linux-first 3D game engine written in Python.

Anura is Faust's renderer subsystem. It owns the window and graphics backend so the rest of the engine does not need to depend on Vulkan details.

## Current checkpoint

The runtime creates a GLFW window, creates a Vulkan window surface, selects a graphics/presentation device, builds a swapchain, and draws a rotating six-colour cube. The cube uses a Vulkan graphics pipeline, a depth attachment, and GLSL shaders compiled to SPIR-V.

## Requirements

- Python 3.11+
- A working Vulkan loader and GPU driver
- GLFW with Vulkan support
- `glslc` (provided by the Arch Linux `shaderc` package)

On Arch Linux:

```bash
sudo pacman -S vulkan-icd-loader vulkan-tools shaderc
```

Make sure the Vulkan driver/ICD for your GPU is installed too. Check Vulkan with `vulkaninfo --summary` and the shader compiler with `glslc --version`.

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

Or:

```bash
python -m faust
```

Close the window to exit.

## Development

Run the tests with:

```bash
pytest
```

## Next build steps

1. Add proper resize and swapchain recreation.
2. Add mesh assets and vertex/index buffer abstractions.
3. Add camera controls and scene transforms.
4. Build the simple Pong test game.
5. Grow the PySide6 editor around the runtime.

The engine is being built in small, testable pieces. A milestone is only marked complete when its code exists and has been checked.
