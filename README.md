# Faust

Faust is a from-scratch 3D game-engine project written in Python.

The project is split into three core parts:

- **Faust** — engine lifecycle and coordination.
- **Anura** — graphics, mesh rendering, and the Vulkan-facing window/rendering layer.
- **Capra** — the 3D physics simulation.

Solenopsis is a possible future optional plugin; it is not part of the core.

## Current development focus

The first physics milestone is deliberately small: **Capra 0.1**, a box falling under gravity onto a horizontal ground plane.

## Project creator

Faust includes a PySide6 desktop project creator. It creates a project directory containing a `.faust` project descriptor and a starter `.fst` script:

```text
MyGame/
├── MyGame.faust
├── scripts/
│   └── main.fst
├── assets/
└── scenes/
```

Install Faust in editable mode and launch the creator:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
faust-project-creator
```

You can also launch it directly with `python -m faust.creator`.

The `.faust` descriptor is JSON for the initial format version. It stores project metadata and the relative path to the entry script. `.fst` is the Faust scripting file extension.

## Anura requirements

Anura's window and Vulkan bootstrap additionally require GLFW, the Python Vulkan bindings, and a working system Vulkan loader/driver. On Arch Linux, install the Vulkan loader and tools with:

```bash
sudo pacman -S vulkan-icd-loader vulkan-tools
```

Install the appropriate Vulkan driver for your GPU separately.

## Run the physics example

```bash
python examples/falling_box.py
```

## Run tests

```bash
pytest
```

## Package layout

```text
faust/
├── __init__.py
├── engine.py
├── creator.py
├── anura/
└── capra/

examples/
└── falling_box.py

tests/
└── test_capra.py
```
