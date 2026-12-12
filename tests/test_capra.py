import pytest

from faust.capra import RigidBody, Vector3, World


def test_vector3_arithmetic():
    assert Vector3(1, 2, 3) + Vector3(3, 2, 1) == Vector3(4, 4, 4)
    assert Vector3(3, 6, 9) / 3 == Vector3(1, 2, 3)
    assert Vector3(1, 2, 3).dot(Vector3(2, 0, 1)) == 5


def test_box_falls_under_gravity():
    world = World()
    box = world.add(RigidBody.box(position=(0, 5, 0)))
    world.step(0.5)
    assert box.position.y < 5
    assert box.velocity.y < 0


def test_box_stops_at_ground():
    world = World()
    box = world.add(RigidBody.box(position=(0, 1, 0), size=(1, 1, 1)))
    for _ in range(120):
        world.step(1 / 60)
    assert box.position.y == pytest.approx(0.5)
    assert box.velocity.y == pytest.approx(0.0)


def test_restitution_bounces():
    world = World()
    box = world.add(
        RigidBody.box(
            position=(0, 0.51, 0),
            size=(1, 1, 1),
            restitution=0.8,
        )
    )
    box.velocity = Vector3(0, -2, 0)
    world.step(1 / 120)
    assert box.position.y >= 0.5
    assert box.velocity.y > 0


def test_static_body_does_not_move():
    world = World()
    box = world.add(RigidBody.box(position=(0, 3, 0), mass=0))
    world.step(1.0)
    assert box.position == Vector3(0, 3, 0)
    assert box.velocity == Vector3()


def test_force_is_applied_for_one_world_step():
    world = World(gravity=Vector3())
    box = world.add(RigidBody.box())
    box.apply_force(Vector3(10, 0, 0))
    world.step(0.1)
    assert box.velocity.x == pytest.approx(1.0)
    world.step(0.1)
    assert box.velocity.x == pytest.approx(1.0)


def test_invalid_delta_time_is_rejected():
    world = World()
    with pytest.raises(ValueError):
        world.step(-0.1)
