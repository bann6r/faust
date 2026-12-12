"""Rigid bodies used by Capra's first box-physics milestone."""

from __future__ import annotations

from dataclasses import dataclass, field

from .vector import Vector3


@dataclass(slots=True)
class RigidBody:
    """An axis-aligned box rigid body.

    The size argument is the full width/height/depth. A mass of zero makes
    the body static. Rotation and angular dynamics are not implemented yet.
    """

    position: Vector3
    half_extents: Vector3
    mass: float = 1.0
    restitution: float = 0.0
    velocity: Vector3 = field(default_factory=Vector3)
    force: Vector3 = field(default_factory=Vector3)

    def __post_init__(self) -> None:
        if self.mass < 0:
            raise ValueError("mass cannot be negative")
        if min(self.half_extents.x, self.half_extents.y, self.half_extents.z) <= 0:
            raise ValueError("box dimensions must all be positive")
        if not 0.0 <= self.restitution <= 1.0:
            raise ValueError("restitution must be between 0 and 1")

    @classmethod
    def box(
        cls,
        position: Vector3 | tuple[float, float, float] = Vector3(),
        size: Vector3 | tuple[float, float, float] = Vector3(1.0, 1.0, 1.0),
        mass: float = 1.0,
        restitution: float = 0.0,
    ) -> RigidBody:
        """Create a box from its center position and full dimensions."""
        pos = position if isinstance(position, Vector3) else Vector3(*position)
        dimensions = size if isinstance(size, Vector3) else Vector3(*size)
        return cls(
            position=pos,
            half_extents=dimensions * 0.5,
            mass=mass,
            restitution=restitution,
        )

    @property
    def is_static(self) -> bool:
        return self.mass == 0.0

    @property
    def inverse_mass(self) -> float:
        return 0.0 if self.is_static else 1.0 / self.mass

    def apply_force(self, force: Vector3) -> None:
        """Accumulate a force to be applied during the next world step."""
        if not self.is_static:
            self.force = self.force + force
