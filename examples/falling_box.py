"""Run Capra's first milestone: a box falling onto a plane."""

from faust.capra import RigidBody, Vector3, World


def main() -> None:
    world = World(gravity=Vector3(0.0, -9.81, 0.0), ground_height=0.0)
    box = RigidBody.box(position=(0.0, 5.0, 0.0), size=(1.0, 1.0, 1.0), mass=1.0)
    world.add(box)

    fixed_dt = 1.0 / 60.0
    for frame in range(240):
        world.step(fixed_dt)
        if frame % 30 == 0 or frame == 239:
            print(
                f"t={((frame + 1) * fixed_dt):5.2f}s  "
                f"position=({box.position.x:6.3f}, {box.position.y:6.3f}, "
                f"{box.position.z:6.3f})  "
                f"velocity_y={box.velocity.y:7.3f}"
            )


if __name__ == "__main__":
    main()
