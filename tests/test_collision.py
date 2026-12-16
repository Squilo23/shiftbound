import random

import pytest

from shiftbound.controls import Controls
from shiftbound.geometry import Rect

from support import HOLD_JUMP, JUMP, LEFT, RIGHT, make_sim, run


def test_wall_stops_running_player_flush():
    sim = make_sim([Rect(100.0, -200.0, 32.0, 200.0)])
    run(sim, 1.5, RIGHT)
    assert sim.player.rect.right == pytest.approx(100.0)
    assert sim.player.vx == 0.0


def test_wall_on_the_left_stops_player_flush():
    sim = make_sim([Rect(-132.0, -200.0, 32.0, 200.0)])
    run(sim, 1.5, LEFT)
    assert sim.player.rect.left == pytest.approx(-100.0)


def test_ceiling_stops_jump():
    ceiling = Rect(-100.0, -80.0, 200.0, 20.0)  # bottom 60 px above the floor
    sim = make_sim([ceiling])
    p = sim.player
    sim.step(JUMP)
    highest = p.rect.top
    for _ in range(60):
        sim.step(HOLD_JUMP)
        highest = min(highest, p.rect.top)
    assert highest == pytest.approx(-60.0)
    assert p.on_ground  # bumped its head and fell back down


def test_jumps_onto_and_stands_on_a_platform():
    platform = Rect(40.0, -60.0, 600.0, 20.0)
    sim = make_sim([platform], abilities=())
    sim.step(Controls(move_x=1, jump_pressed=True, jump_held=True))
    run(sim, 1.0, Controls(move_x=1, jump_held=True))
    run(sim, 0.3)
    p = sim.player
    assert p.on_ground
    assert p.rect.bottom == pytest.approx(-60.0)


def test_player_never_ends_a_step_inside_solid_geometry():
    """Randomized input with every ability, in a pit with a low ceiling and a ledge."""
    solids = [
        Rect(-300.0, -400.0, 40.0, 400.0),  # left wall
        Rect(300.0, -400.0, 40.0, 400.0),  # right wall
        Rect(-260.0, -400.0, 560.0, 20.0),  # roof
        Rect(60.0, -150.0, 120.0, 122.0),  # low block (bottom 28 px above the floor)
        Rect(-200.0, -120.0, 100.0, 12.0),  # thin ledge
    ]
    sim = make_sim(solids)
    rng = random.Random(1234)
    controls = Controls()
    for n in range(6000):
        if n % 8 == 0:
            controls = Controls(
                move_x=rng.choice((-1, 0, 1)),
                move_y=rng.choice((-1, 0, 1)),
                jump_held=rng.random() < 0.6,
                jump_pressed=rng.random() < 0.3,
                dash_pressed=rng.random() < 0.15,
                slide_pressed=rng.random() < 0.15,
            )
        sim.step(controls)
        controls = controls.held_only()
        rect = sim.player.rect
        assert not any(rect.overlaps(s) for s in sim.world.solids), f"step {n}: {rect}"
