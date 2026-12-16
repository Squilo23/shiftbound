"""Axis-aligned rectangles and swept collision against solid rectangles."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

# Tolerance for float comparisons between edges that should be flush.
EPS = 1e-6


@dataclass(frozen=True, slots=True)
class Rect:
    """Float axis-aligned box. (x, y) is the top-left corner; y points down."""

    x: float
    y: float
    w: float
    h: float

    @property
    def left(self) -> float:
        return self.x

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def top(self) -> float:
        return self.y

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def center(self) -> tuple[float, float]:
        return (self.x + self.w / 2, self.y + self.h / 2)

    def overlaps(self, other: Rect) -> bool:
        """True if the interiors intersect. Rects that only share an edge do not overlap."""
        return (
            self.left < other.right
            and self.right > other.left
            and self.top < other.bottom
            and self.bottom > other.top
        )

    def moved(self, dx: float, dy: float) -> Rect:
        return Rect(self.x + dx, self.y + dy, self.w, self.h)


def sweep_x(rect: Rect, dx: float, solids: Iterable[Rect]) -> tuple[float, bool]:
    """Move `rect` horizontally by `dx`, stopping flush against the first solid in the way.

    The whole path is checked, so no speed can tunnel through a thin solid.
    Solids the rect only touches along its top or bottom edge (e.g. the floor
    it stands on) don't block. Returns (new x, whether a solid blocked the move).
    """
    new_x = rect.x + dx
    hit = False
    for s in solids:
        if s.top >= rect.bottom - EPS or s.bottom <= rect.top + EPS:
            continue  # no vertical overlap: can't be in the way
        if dx > 0 and s.left >= rect.right - EPS and new_x + rect.w > s.left:
            new_x = s.left - rect.w
            hit = True
        elif dx < 0 and s.right <= rect.left + EPS and new_x < s.right:
            new_x = s.right
            hit = True
    return new_x, hit


def sweep_y(rect: Rect, dy: float, solids: Iterable[Rect]) -> tuple[float, bool]:
    """Vertical counterpart of sweep_x. Returns (new y, whether a solid blocked the move)."""
    new_y = rect.y + dy
    hit = False
    for s in solids:
        if s.left >= rect.right - EPS or s.right <= rect.left + EPS:
            continue  # no horizontal overlap
        if dy > 0 and s.top >= rect.bottom - EPS and new_y + rect.h > s.top:
            new_y = s.top - rect.h
            hit = True
        elif dy < 0 and s.bottom <= rect.top + EPS and new_y < s.bottom:
            new_y = s.bottom
            hit = True
    return new_y, hit
