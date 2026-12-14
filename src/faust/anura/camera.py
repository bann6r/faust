"""Camera state and first-person camera controls for Anura."""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin, sqrt
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .window import Window


@dataclass(slots=True)
class Camera:
    """A perspective camera using a world-up Y axis and degree rotations."""

    position: tuple[float, float, float] = (6.0, 5.0, 8.0)
    yaw_degrees: float = -126.86989764584402
    pitch_degrees: float = -21.80140948635181
    field_of_view: float = 60.0
    near_clip: float = 0.1
    far_clip: float = 100.0

    def __post_init__(self) -> None:
        if len(self.position) != 3:
            raise ValueError("Camera position must contain exactly three values.")
        if not 1.0 < self.field_of_view < 179.0:
            raise ValueError("Camera field of view must be between 1 and 179 degrees.")
        if self.near_clip <= 0.0 or self.far_clip <= self.near_clip:
            raise ValueError("Camera clip distances must satisfy 0 < near < far.")
        self.pitch_degrees = max(-89.0, min(89.0, self.pitch_degrees))

    @property
    def forward(self) -> tuple[float, float, float]:
        """Return the normalized direction the camera is facing."""
        yaw = radians(self.yaw_degrees)
        pitch = radians(self.pitch_degrees)
        return (
            cos(pitch) * cos(yaw),
            sin(pitch),
            cos(pitch) * sin(yaw),
        )

    @property
    def right(self) -> tuple[float, float, float]:
        """Return the camera's horizontal right direction."""
        yaw = radians(self.yaw_degrees)
        return (-sin(yaw), 0.0, cos(yaw))

    def move(self, x: float, y: float, z: float) -> None:
        """Translate the camera in world-space units."""
        px, py, pz = self.position
        self.position = (px + x, py + y, pz + z)

    def rotate(self, yaw_delta: float, pitch_delta: float) -> None:
        """Rotate the camera in degrees, clamping pitch before it flips."""
        self.yaw_degrees = (self.yaw_degrees + yaw_delta) % 360.0
        self.pitch_degrees = max(
            -89.0,
            min(89.0, self.pitch_degrees + pitch_delta),
        )


class CameraController:
    """Maps keyboard movement and right-mouse dragging to a Camera."""

    def __init__(self, movement_speed: float = 5.0, mouse_sensitivity: float = 0.12):
        if movement_speed <= 0.0:
            raise ValueError("Camera movement speed must be positive.")
        if mouse_sensitivity <= 0.0:
            raise ValueError("Mouse sensitivity must be positive.")
        self.movement_speed = movement_speed
        self.mouse_sensitivity = mouse_sensitivity
        self._mouse_captured = False
        self._last_cursor: tuple[float, float] | None = None

    def update(self, window: Window, camera: Camera, delta_time: float) -> None:
        """Read input and update the camera once per frame."""
        if delta_time < 0.0:
            raise ValueError("Camera delta time cannot be negative.")

        forward_x, _, forward_z = camera.forward
        forward_length = sqrt(forward_x * forward_x + forward_z * forward_z)
        if forward_length > 0.0:
            forward_x /= forward_length
            forward_z /= forward_length

        right_x, _, right_z = camera.right
        move_x = 0.0
        move_y = 0.0
        move_z = 0.0

        if window.key_down("W"):
            move_x += forward_x
            move_z += forward_z
        if window.key_down("S"):
            move_x -= forward_x
            move_z -= forward_z
        if window.key_down("D"):
            move_x += right_x
            move_z += right_z
        if window.key_down("A"):
            move_x -= right_x
            move_z -= right_z
        if window.key_down("SPACE"):
            move_y += 1.0
        if window.key_down("LEFT_SHIFT"):
            move_y -= 1.0

        move_length = sqrt(move_x * move_x + move_y * move_y + move_z * move_z)
        if move_length > 0.0:
            distance = self.movement_speed * delta_time / move_length
            camera.move(
                move_x * distance,
                move_y * distance,
                move_z * distance,
            )

        if window.mouse_button_down("right"):
            if not self._mouse_captured:
                window.set_cursor_captured(True)
                self._mouse_captured = True
                self._last_cursor = window.cursor_position
            else:
                cursor = window.cursor_position
                if self._last_cursor is not None:
                    delta_x = cursor[0] - self._last_cursor[0]
                    delta_y = cursor[1] - self._last_cursor[1]
                    camera.rotate(
                        delta_x * self.mouse_sensitivity,
                        -delta_y * self.mouse_sensitivity,
                    )
                self._last_cursor = cursor
        elif self._mouse_captured:
            window.set_cursor_captured(False)
            self._mouse_captured = False
            self._last_cursor = None
