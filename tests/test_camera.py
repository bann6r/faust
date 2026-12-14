"""Tests for Anura camera state and movement."""

from math import isclose, sqrt

from faust.anura.camera import Camera


def test_default_camera_faces_toward_the_origin() -> None:
    camera = Camera()
    forward = camera.forward

    assert forward[0] < 0.0
    assert forward[1] < 0.0
    assert forward[2] < 0.0
    assert isclose(sqrt(sum(value * value for value in forward)), 1.0)


def test_camera_rotation_clamps_pitch() -> None:
    camera = Camera()
    camera.rotate(15.0, 200.0)

    assert camera.yaw_degrees > -360.0
    assert camera.pitch_degrees == 89.0


def test_camera_move_changes_world_position() -> None:
    camera = Camera(position=(1.0, 2.0, 3.0))
    camera.move(2.0, -1.0, 4.0)

    assert camera.position == (3.0, 1.0, 7.0)
