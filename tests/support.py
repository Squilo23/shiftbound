"""Shared helpers for building small, isolated test worlds and driving them.

Test geometry lives here and in the tests themselves: it is independent of
the app's floor world and debug test bench.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from shiftbound.abilities import ALL_ABILITIES, Ability
from shiftbound.config import FIXED_DT, PlayerConfig
from shiftbound.controls import Controls
from shiftbound.geometry import Rect
from shiftbound.simulation import Simulation
from shiftbound.world import World

# Floor top at y=0, far wider than any test travels.
FLOOR = Rect(-5000.0, 0.0, 10000.0, 100.0)

IDLE = Controls()
RIGHT = Controls(move_x=1)
LEFT = Controls(move_x=-1)
JUMP = Controls(jump_pressed=True, jump_held=True)  # press and keep holding
HOLD_JUMP = Controls(jump_held=True)


def make_sim(
    solids: Iterable[Rect] = (),
    hazards: Iterable[Rect] = (),
    *,
    abilities: Iterable[Ability] = ALL_ABILITIES,
    floor: bool = True,
    spawn: tuple[float, float] = (0.0, 0.0),
    kill_y: float | None = None,
    **config_overrides,
) -> Simulation:
    """A simulation with an optional floor (top at y=0) plus the given geometry."""
    world = World(
        solids=([FLOOR] if floor else []) + list(solids),
        hazards=list(hazards),
        spawn=spawn,
        kill_y=kill_y,
    )
    return Simulation(world, PlayerConfig(**config_overrides), abilities=abilities)


def steps_for(seconds: float) -> int:
    return round(seconds / FIXED_DT)


def run(sim: Simulation, seconds: float, controls: Controls = IDLE) -> None:
    for _ in range(steps_for(seconds)):
        sim.step(controls)


def run_until(
    sim: Simulation,
    condition: Callable[[Simulation], bool],
    controls: Controls = IDLE,
    max_seconds: float = 5.0,
) -> int:
    """Step until `condition(sim)` holds; returns the steps taken. Fails if it never does."""
    if condition(sim):
        return 0
    for n in range(1, steps_for(max_seconds) + 1):
        sim.step(controls)
        if condition(sim):
            return n
    raise AssertionError(f"condition not reached within {max_seconds} s")


def press(**fields) -> Controls:
    """Controls for one step, e.g. press(dash_pressed=True, move_x=1)."""
    return Controls(**fields)
