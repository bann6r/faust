# faust

faust is a linux-first 3d game engine written in python.

anura is faust's renderer subsystem. it owns the window and graphics backend so the rest of the engine does not need to depend on vulkan details.

## current checkpoint

the runtime creates a glfw window, initializes vulkan presentation, and renders a rotating six-colour cube above a 20 x 20 ground plane. anura uses a perspective camera with keyboard movement and right-mouse look. the scene uses a vulkan graphics pipeline, depth testing, and glsl shaders compiled to spir-v.

## camera controls

- **w/a/s/d:** move around the scene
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

close the window to exit.

## development

run the tests with:

```bash
pytest
```

## next build steps

1. add proper resize and swapchain recreation.
2. add reusable mesh and vertex/index buffer abstractions.
3. add scene objects, transforms, and basic lighting/materials.
4. build the simple pong test game.
5. grow the pyside6 editor around the runtime.
6. keep expanding faust and its editor into a complete game-development workflow, with the tools needed to create, manage, build, and run games.

the engine is being built in small, testable pieces. a milestone is only marked complete when its code exists and has been checked.
