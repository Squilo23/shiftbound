"""Static geometry the player moves through."""

from __future__ import annotations

from dataclasses import dataclass, field

from .geometry import Rect


@dataclass
class World:
    """Solid rectangles block movement, hazard rectangles hurt on contact.

    `spawn` is where the player's feet (bottom-center) start. Falling below
    `kill_y` is fatal; None disables that check.
    """

    solids: list[Rect]
    hazards: list[Rect] = field(default_factory=list)
    spawn: tuple[float, float] = (0.0, 0.0)
    kill_y: float | None = None


def floor_world() -> World:
    """The default runtime environment: one wide, finite floor and nothing else.

    Walking off either end drops the player onto the kill plane.
    """
    return World(solids=[Rect(-1600.0, 0.0, 3200.0, 64.0)], spawn=(0.0, 0.0), kill_y=800.0)


def bench_world() -> World:
    """Debug test bench, toggled with B in the app: the floor plus a few shapes
    for trying mechanics by hand. Not a level, and not used by automated tests.
    """
    world = floor_world()
    world.solids += [
        Rect(300.0, -300.0, 240.0, 272.0),  # low block, 28 px above the floor: slide under it
        Rect(760.0, -480.0, 32.0, 400.0),  # wall-jump shaft, left wall (raised so you can walk in)
        Rect(940.0, -560.0, 32.0, 560.0),  # wall-jump shaft, right wall
    ]
    world.hazards.append(Rect(1150.0, -12.0, 120.0, 12.0))  # damage strip on the floor
    return world
