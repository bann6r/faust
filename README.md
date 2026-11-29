# Faust

Faust is a game engine. **Anura** is its rendering subsystem.

The project is under active development. Faust owns the game-facing engine API and application foundation; Anura owns rendering backends and GPU presentation.

## Architecture

- `faust` — the game engine package and repository identity
- `faust.anura` — the Anura rendering API
- OpenGL 3.3 forward metallic/roughness rendering (GGX + Smith)
- Vulkan 1.0 instance, device, swapchain, graphics pipeline, synchronization, and presentation
- Mesh instances, materials, directional lighting, perspective cameras, FBX import, and optional EXR backgrounds

Import the engine and renderer separately:

```python
from faust import anura, engine

scene = engine.Scene()
renderer = anura.Renderer(context)
```

The established OpenGL scene path is currently the feature-rich sample. The Vulkan backend is an early triangle-only prototype and has not yet reached feature parity.

## Install

```sh
python -m pip install -r requirements.txt
```

FBX import needs PyAssimp and the native Assimp library. See [docs/asset_importing.md](docs/asset_importing.md). EXR skyboxes need OpenEXR.

Vulkan development additionally needs the Vulkan SDK and `glslc` on PATH.

## Run

Run the current scene sample:

```sh
python game.py
```

Run the Vulkan bring-up sample:

```sh
python game_vulkan.py
```

Press Escape to close either sample.

## Test

```sh
python -m pytest -q
```

CPU-side tests do not create a window or require a graphics driver.

See [docs/anura-roadmap.md](docs/anura-roadmap.md) for the renderer roadmap.

---

Faust is a work in progress.
