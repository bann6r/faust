# Faust

Faust is a from-scratch 3D game-engine project written in Python.

The project is split into three core parts:

- **Faust** — engine lifecycle and coordination.
- **Anura** — graphics, mesh rendering, and the Vulkan-facing window/rendering layer.
- **Capra** — the 3D physics simulation.

Solenopsis is a possible future optional plugin; it is not part of the core.

## Current development focus

The first milestone is deliberately small: **Capra 0.1**, a box falling under gravity onto a horizontal ground plane.

Capra currently implements:
- Vector3 math
- dynamic and static box rigid bodies
- gravity and accumulated forces
- semi-implicit Euler integration
- box-versus-ground-plane collision response
- restitution (bouncing)
- substepping for more stable updates

Rotation, box-to-box collisions, friction, and articulated constraints are not implemented yet.

## Install

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Anura's window and Vulkan bootstrap additionally require GLFW, the Python Vulkan bindings, and a working system Vulkan loader/driver. On Arch Linux, install the Vulkan loader and tools with:

```bash
sudo pacman -S vulkan-icd-loader vulkan-tools
```

Install the appropriate Vulkan driver for your GPU separately.

## Run the physics example

```bash
python examples/falling_box.py
```

This example is intentionally a terminal simulation so Capra can be developed and tested independently of Anura.

## Run tests

```bash
pytest
```

## Package layout

```text
faust/
├── __init__.py
├── engine.py
├── anura/
│   ├── __init__.py
│   ├── window.py
│   └── renderer.py
└── capra/
    ├── __init__.py
    ├── vector.py
    ├── body.py
    ├── collision.py
    └── world.py

examples/
└── falling_box.py

tests/
└── test_capra.py
```

Anura currently provides a GLFW no-API window and a minimal Vulkan-instance bootstrap. Actual mesh buffers, graphics pipelines, materials, lighting, and drawing are future Anura milestones.
