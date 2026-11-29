# Importing 3D assets

Faust currently imports **GLB/glTF** mesh geometry through Trimesh. The importer
copies vertex positions, normals, UV0, and node transforms into Faust-owned
`MeshData` objects. It does not require PyAssimp or the native Assimp library.

## Install

Trimesh is included in the normal project requirements:

```powershell
python -m pip install -r requirements.txt
```

## Supported path

`engine.load_meshes(path)` accepts `.glb` and `.gltf` files. It returns one
`MeshData` per scene mesh instance. Positions and normals are transformed by
the glTF node transform, then positions, normals, and UV channel 0 are expanded
into a non-indexed triangle stream.

The sample model is:

- `assets/boulder_01_4k.glb`

The sample currently uses a simple stone-colored Faust material. Although GLB
can contain PBR materials and embedded textures, Faust's importer does not yet
transfer those material definitions or texture images into its material
system. That is a separate renderer/asset-pipeline task.

For FBX, OBJ, or other source formats, export to GLB from Blender first.

## Vulkan migration status

The current Vulkan sample draws a procedural triangle and does not yet upload
`MeshData` into Vulkan vertex/index buffers. The PBR material, texture,
normal-map, and EXR skybox paths have not yet been ported to Vulkan.

The importer currently targets triangle meshes with normals and UV0. It does
not yet expose tangents, skinning, animation, multiple UV sets, or per-material
texture binding.
