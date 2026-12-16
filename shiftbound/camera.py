"""A camera that smoothly follows a point in world space."""

from __future__ import annotations

import math


class Camera:
    """Tracks the world-space point shown at the center of the view.

    `follow` uses exponential smoothing with a dt-correct factor, so the
    camera's lag depends on elapsed time, not on how often it is updated.
    """

    def __init__(self, view_width: float, view_height: float, follow_rate: float = 8.0) -> None:
        self.view_width = view_width
        self.view_height = view_height
        self.follow_rate = follow_rate  # higher = tighter tracking (1/s)
        self.x = 0.0
        self.y = 0.0

    def snap_to(self, x: float, y: float) -> None:
        self.x, self.y = x, y

    def follow(self, target_x: float, target_y: float, dt: float) -> None:
        t = 1.0 - math.exp(-self.follow_rate * dt)
        self.x += (target_x - self.x) * t
        self.y += (target_y - self.y) * t

    def world_to_screen(self, x: float, y: float) -> tuple[float, float]:
        return (x - self.x + self.view_width / 2, y - self.y + self.view_height / 2)
