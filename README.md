# Faust

Faust is a Linux-first 3D game engine written in Python.

Anura is Faust's renderer subsystem. It owns the window and graphics backend so the rest of the engine does not need to depend on Vulkan details.

## Current checkpoint

The first runtime checkpoint creates a GLFW desktop window and initializes a Vulkan instance through Anura. It is deliberately **not a renderer yet**: device selection, a presentation surface, the swapchain, and frame rendering are the next graphics milestones.

## Requirements

- Python 3.11+
- A working Vulkan loader and GPU driver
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

1. Window and Vulkan instance bootstrap.
2. Physical-device selection and a presentation surface.
3. Swapchain and a frame-clear pass.
4. First triangle, then a cube and camera.
5. Use those pieces to build the first small Pong test game.
6. Grow the PySide6 editor around the working runtime.

The engine is being built in small, testable pieces. A milestone is only marked complete when its code exists and has been checked.
