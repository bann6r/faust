"""Capra physics world and time integration."""

from __future__ import annotations

from math import ceil, isfinite

from .body import RigidBody
from .collision import resolve_ground_plane
from .vector import Vector3


class World:
    """A simple 3D world containing box rigid bodies and a ground plane."""

    def __init__(
        self,
        gravity: Vector3 = Vector3(0.0, -9.81, 0.0),
        ground_height: float = 0.0,
        max_substep: float = 1.0 / 120.0,
    ) -> None:
        if max_substep <= 0:
            raise ValueError("max_substep must be greater than zero")
        self.gravity = gravity
        self.ground_height = ground_height
        self.max_substep = max_substep
        self.bodies: list[RigidBody] = []

    def add(self, body: RigidBody) -> RigidBody:
        if body not in self.bodies:
            self.bodies.append(body)
        return body

    def remove(self, body: RigidBody) -> None:
        self.bodies.remove(body)

    def step(self, delta_time: float) -> None:
        """Advance the world using semi-implicit Euler integration."""
        if not isfinite(delta_time) or delta_time < 0.0:
            raise ValueError("delta_time must be a finite, non-negative number")
        if delta_time == 0.0:
            return

        steps = max(1, ceil(delta_time / self.max_substep))
        step_time = delta_time / steps

        for _ in range(steps):
            for body in self.bodies:
                if body.is_static:
                    continue

                acceleration = self.gravity + body.force * body.inverse_mass
                body.velocity = body.velocity + acceleration * step_time
                body.position = body.position + body.velocity * step_time
                resolve_ground_plane(body, self.ground_height)

        for body in self.bodies:
            body.force = Vector3()
