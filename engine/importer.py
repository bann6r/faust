"""glTF/GLB mesh import boundary. Faust owns the resulting mesh data."""

from pathlib import Path

import numpy as np
import trimesh

try:
    from .mesh import MeshData
except ImportError:  # Supports direct execution of engine/__init__.py.
    from mesh import MeshData


def _scene_instances(scene):
    """Yield (node name, geometry name, transform, geometry) for scene nodes."""
    for node_name in scene.graph.nodes_geometry:
        transform, geometry_name = scene.graph[node_name]
        geometry = scene.geometry[geometry_name]
        yield node_name, geometry_name, np.asarray(transform, dtype=np.float64), geometry


def _transform_normals(normals, transform):
    """Transform normals with the inverse-transpose of the node transform."""
    normal_matrix = np.linalg.inv(transform[:3, :3]).T
    transformed = np.asarray(normals, dtype=np.float64) @ normal_matrix.T
    lengths = np.linalg.norm(transformed, axis=1, keepdims=True)
    lengths[lengths == 0.0] = 1.0
    return (transformed / lengths).astype(np.float32)


def load_meshes(path) -> list[MeshData]:
    """Load a GLB/glTF scene into Faust-owned triangle vertex arrays.

    Each expanded vertex contains eight float32 values: position(3), normal(3),
    and UV0(2). Node transforms are baked into the returned positions and
    normals, so callers can render each returned MeshData directly.

    Faust currently accepts GLB/glTF here; convert FBX/OBJ sources to GLB
    before loading them.
    """
    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Model file not found: {source}")

    if source.suffix.lower() not in {".glb", ".gltf"}:
        raise ValueError(
            f"Unsupported model format: {source.suffix or '(no extension)'}. "
            "Faust's mesh importer currently accepts .glb and .gltf files. "
            "Convert this model to GLB first."
        )

    try:
        scene = trimesh.load(source, file_type=source.suffix.lstrip(".").lower(),
                             force="scene", process=False)
    except Exception as exc:
        raise ValueError(f"Could not import glTF model '{source}': {exc}") from exc

    if not isinstance(scene, trimesh.Scene):
        raise ValueError(f"Expected a glTF scene in: {source}")

    output = []
    for index, (node_name, geometry_name, transform, geometry) in enumerate(
        _scene_instances(scene)
    ):
        positions = np.asarray(geometry.vertices, dtype=np.float32)
        faces = np.asarray(geometry.faces, dtype=np.int64)

        if positions.ndim != 2 or positions.shape[1] != 3 or not len(positions):
            continue
        if faces.ndim != 2 or faces.shape[1] != 3 or not len(faces):
            continue
        if np.any(faces < 0) or np.any(faces >= len(positions)):
            raise ValueError(f"Mesh '{node_name}' contains an invalid face index")

        # Apply the glTF node transform before handing geometry to the renderer.
        homogeneous = np.column_stack(
            (positions.astype(np.float64), np.ones(len(positions)))
        )
        world_positions = (homogeneous @ transform.T)[:, :3].astype(np.float32)

        normals = np.asarray(geometry.vertex_normals, dtype=np.float32)
        if normals.shape != positions.shape or not np.isfinite(normals).all():
            raise ValueError(f"Mesh '{node_name}' has missing or invalid normals")
        world_normals = _transform_normals(normals, transform)

        visual = getattr(geometry, "visual", None)
        uv_values = getattr(visual, "uv", None)
        if uv_values is not None:
            uv_values = np.asarray(uv_values, dtype=np.float32)
        if uv_values is None or uv_values.shape != (len(positions), 2):
            uvs = np.zeros((len(positions), 2), dtype=np.float32)
        else:
            uvs = uv_values

        packed = np.concatenate((world_positions, world_normals, uvs), axis=1)
        expanded = packed[faces.reshape(-1)]
        if not np.isfinite(expanded).all():
            raise ValueError(f"Mesh '{node_name}' contains non-finite vertex data")

        output.append(
            MeshData(
                vertices=np.ascontiguousarray(expanded, dtype=np.float32),
                name=str(node_name or geometry_name or f"mesh_{index}"),
                material_index=index,
            )
        )

    if not output:
        raise ValueError(f"No renderable triangle meshes found in: {source}")
    return output
