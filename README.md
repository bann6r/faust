# faust

faust is a ~~python-first~~ python game engine with **Anura**, its GPU accelerated rendering subsystem. ~~built on moderngl~~ PLANNING TO GO FULL VULKAN SHIT

this rubbish application owns the window and OpenGL context for the currently working sample. Anura handles rendering; the Vulkan backend is being built alongside the OpenGL path, because apparently one graphics API wasn't enough.

## capabilities

- Anura OpenGL 3.3 forward metallic/roughness renderer (GGX + Smith)
- mesh instances, materials, directional lighting, perspective cameras
- GLB/glTF mesh import through Trimesh
- sRGB base-color texture sampling with mipmaps
- optional equirectangular EXR background
- headless CPU-side camera, material, scene, and capability tests
- Vulkan instance, device, swapchain, render pass and graphics pipeline
- Vulkan command buffers, synchronization and presentation
- ~~one (1) procedural triangle. groundbreaking.~~ currently the Vulkan sample
- a PySide6 desktop GUI, because apparently the terminal wasn't enough

faust is inspired by Unreal's renderer, but faust is an engine foundation, not a full Unreal replacement.

## run the GUI

```sh
python gui.py
```

the GUI uses the bundled Onest variable font everywhere, including Qt dialogs and error/info popups. Material Symbols is used for ligature icons (`home` becomes an icon, you know the drill). dark mode is on by default.

## run the sample

```sh
python game.py
```

this runs the scene renderer with the boulder GLB and optional EXR skybox. GLB material textures are not wired into Faust materials yet, so the sample currently uses a simple stone-colored material.

to run the tiny Vulkan bring-up sample instead:

```sh
python game_vulkan.py
```

## install

~~python 3.10+ is recommended~~ GO FULL PYTHON 3.12+

```sh
python -m pip install -r requirements.txt
```

GLB/glTF mesh import uses Trimesh. Convert other model formats to GLB before importing. See [docs/asset_importing.md](docs/asset_importing.md). EXR skyboxes need OpenEXR.

Vulkan development additionally needs the Vulkan SDK and `glslc` on PATH.

## test

```sh
python -m pytest -q
```

CPU-side tests do not create a window or require a graphics driver.

see [docs/anura-roadmap.md](docs/anura-roadmap.md) for the ~~boring technical details~~ sacred scrolls.

---

faust IS IN WIP btw.
