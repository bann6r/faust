import numpy as np
import pytest
import trimesh

from engine.importer import load_meshes


def _write_triangle_glb(path):
    geometry = trimesh.Trimesh(
        vertices=np.array(
            [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
            dtype=np.float64,
        ),
        faces=np.array([[0, 1, 2]], dtype=np.int64),
        process=False,
    )
    geometry.visual = trimesh.visual.TextureVisuals(
        uv=np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    )

    scene = trimesh.Scene()
    transform = np.eye(4)
    transform[:3, 3] = [2.0, 3.0, 4.0]
    scene.add_geometry(
        geometry,
        geom_name="triangle",
        node_name="triangle_node",
        transform=transform,
    )
    path.write_bytes(trimesh.exchange.gltf.export_glb(scene))


def test_load_glb_bakes_node_transform_and_returns_faust_mesh_data(tmp_path):
    path = tmp_path / "triangle.glb"
    _write_triangle_glb(path)

    meshes = load_meshes(path)

    assert len(meshes) == 1
    mesh = meshes[0]
    assert mesh.name == "triangle_node"
    assert mesh.vertices.shape == (3, 8)
    np.testing.assert_allclose(mesh.vertices[0, :3], [2.0, 3.0, 4.0])
    np.testing.assert_allclose(mesh.vertices[:, 3:6], [0.0, 0.0, 1.0])
    assert np.isfinite(mesh.vertices).all()


def test_load_meshes_rejects_non_gltf_formats(tmp_path):
    path = tmp_path / "model.fbx"
    path.write_bytes(b"not an FBX file")

    with pytest.raises(ValueError, match="currently accepts .glb and .gltf"):
        load_meshes(path)
