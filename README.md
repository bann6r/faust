# faust

faust is a linux-first 3d game engine written in python.

anura is faust's renderer subsystem. it owns the window and graphics backend so the rest of the engine does not need to depend on vulkan details.

## current checkpoint

the runtime creates a glfw window, initializes vulkan presentation, and renders two static six-colour cubes above a 20 x 20 ground grid. both cubes share one mesh. anura uses a perspective camera with keyboard movement and right-mouse look. the renderer now gets geometry from python-side vertex and index data instead of generating it from `gl_VertexIndex` in the vertex shader.

the new `Buffer` and `Mesh` resources are merged into `main`. the mesh-buffer checkpoint still needs its local test and runtime pass before it gets marked complete: `pytest`, `faust --debug`, a visual check, and a resize check with no Vulkan validation errors.

## checkpoints

- [x] **vulkan runtime:** glfw window, vulkan presentation, perspective camera, depth testing, and shader compilation.
- [x] **stabilize anura:** debug validation through `faust --debug`, minimize handling, and swapchain resize/recreation.
- [ ] **reusable mesh data:** `Buffer` and `Mesh` own vertex/index buffers, and render items draw indexed meshes. implementation is in `main`; local runtime verification is still pending.

## camera controls

- **w/a/s/d:** move around the level
- **space / left shift:** move up and down
- **hold right mouse button + move mouse:** look around

## requirements

- python 3.11+
- a working vulkan loader and gpu driver
- glfw with vulkan support
- `glslc` (provided by the arch linux `shaderc` package)

on arch linux:

```bash
sudo pacman -S vulkan-icd-loader vulkan-tools shaderc
```

make sure the vulkan driver/icd for your gpu is installed too. check vulkan with `vulkaninfo --summary` and the shader compiler with `glslc --version`.

## startup checks

before opening a window, `faust` checks that the `vulkan` and `glfw` python bindings can be imported, that the vulkan loader is available, and that `glslc` is installed. if something is missing, it prints the detected problems and exits before starting the runtime.

`faust --debug` also checks for `VK_LAYER_KHRONOS_validation` and `VK_EXT_debug_utils`. on arch linux, install the validation layer with:

```bash
sudo pacman -S vulkan-validation-layers
```

## install

```bash
git clone https://github.com/bann6r/faust.git
cd faust

python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## run

```bash
faust
```

or:

```bash
python -m faust
```

to enable vulkan validation while running:

```bash
faust --debug
```

close the window to exit.

## development

run the tests with:

```bash
pytest
```

## next checkpoint

**step 3: level objects, transforms, and basic lighting/materials.**

the first visual win is normals + directional lighting: add a normal to the mesh vertex data and use a simple diffuse term, `max(dot(normal, lightDir), 0.0)`, to give the cubes actual light and shade.

faust is being built in small, testable pieces. a checkpoint only gets marked complete when its code exists and has been checked.
