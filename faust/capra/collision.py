"""Collision response for Capra's initial ground-plane milestone."""

from __future__ import annotations

from .body import RigidBody
from .vector import Vector3


def resolve_ground_plane(body: RigidBody, ground_height: float = 0.0) -> bool:
    """Keep an axis-aligned box above a horizontal plane.

    Returns True when a penetration was corrected. The plane normal points
    upward (+Y). This handles only the first Capra milestone.
    """
    if body.is_static:
        return False

    box_bottom = body.position.y - body.half_extents.y
    if box_bottom >= ground_height:
        return False

    body.position = Vector3(
        body.position.x,
        ground_height + body.half_extents.y,
        body.position.z,
    )

    if body.velocity.y < 0.0:
        bounce_speed = -body.velocity.y * body.restitution
        if bounce_speed < 0.05:
            bounce_speed = 0.0
        body.velocity = Vector3(
            body.velocity.x,
            bounce_speed,
            body.velocity.z,
        )

    return True
