import random

import pytest

from shiftbound.config import FIXED_DT, PlayerConfig
from shiftbound.controls import Controls
from shiftbound.geometry import Rect

from support import HOLD_JUMP, IDLE, JUMP, LEFT, RIGHT, make_sim, run, run_until, steps_for

CFG = PlayerConfig()


def test_player_spawns_standing_on_the_floor():
    sim = make_sim()
    p = sim.player
    assert p.on_ground
    assert p.rect.bottom == 0.0
    assert (p.vx, p.vy) == (0.0, 0.0)


def test_falls_under_gravity_and_comes_to_rest_on_floor():
    sim = make_sim(spawn=(0.0, -200.0))
    p = sim.player
    assert not p.on_ground
    sim.step(IDLE)
    assert p.vy == pytest.approx(CFG.gravity * FIXED_DT)
    run(sim, 1.0)
    assert p.on_ground
    assert p.rect.bottom == pytest.approx(0.0)
    assert p.vy == 0.0


def test_fall_speed_is_capped():
    sim = make_sim(floor=False)
    run(sim, 2.0)
    assert sim.player.vy == CFG.max_fall_speed


def test_runs_up_to_top_speed_then_decelerates_to_a_stop():
    sim = make_sim()
    p = sim.player
    run(sim, 0.5, RIGHT)
    assert p.vx == CFG.run_speed
    assert p.facing == 1
    run(sim, CFG.run_speed / CFG.ground_decel + 0.02, IDLE)
    assert p.vx == 0.0
    run(sim, 0.5, LEFT)
    assert p.vx == -CFG.run_speed
    assert p.facing == -1


def test_jump_reaches_expected_apex():
    sim = make_sim()
    p = sim.player
    sim.step(JUMP)
    highest = p.rect.bottom
    while not p.on_ground:
        sim.step(HOLD_JUMP)
        highest = min(highest, p.rect.bottom)
    expected = CFG.jump_speed**2 / (2 * CFG.gravity)
    assert -highest == pytest.approx(expected, abs=CFG.jump_speed * FIXED_DT)


def _apex_height(sim, hold_steps):
    p = sim.player
    sim.step(JUMP)
    highest = p.rect.bottom
    for n in range(steps_for(1.0)):
        sim.step(Controls(jump_held=n < hold_steps))
        highest = min(highest, p.rect.bottom)
    return -highest


def test_releasing_jump_early_gives_a_lower_jump():
    full = _apex_height(make_sim(), hold_steps=1000)
    short = _apex_height(make_sim(), hold_steps=3)
    assert short < full * 0.5


def test_no_jump_in_midair_without_abilities():
    sim = make_sim(spawn=(0.0, -300.0), abilities=())
    run(sim, 0.2)
    sim.step(JUMP)
    assert sim.player.vy > 0


def _walk_off_ledge(**overrides):
    ledge = Rect(-200.0, 0.0, 200.0, 50.0)  # ends at x=0, nothing beyond
    sim = make_sim([ledge], floor=False, spawn=(-20.0, 0.0), abilities=(), **overrides)
    run_until(sim, lambda s: not s.player.on_ground, RIGHT)
    return sim


def test_coyote_time_allows_jump_just_after_leaving_ledge():
    sim = _walk_off_ledge()
    run(sim, CFG.coyote_time / 2, RIGHT)
    sim.step(JUMP)
    assert sim.player.vy < 0


def test_no_jump_after_coyote_time_expires():
    sim = _walk_off_ledge()
    run(sim, CFG.coyote_time + 0.05, RIGHT)
    sim.step(JUMP)
    assert sim.player.vy > 0


def test_jump_buffer_fires_jump_on_landing():
    # Falls ~6 px (about 0.07 s), less than the 0.1 s buffer.
    sim = make_sim(spawn=(0.0, -6.0), abilities=())
    p = sim.player
    sim.step(JUMP)
    assert p.vy > 0  # nothing to jump from yet
    run_until(sim, lambda s: s.player.vy < 0, HOLD_JUMP, max_seconds=CFG.jump_buffer_time)


def test_jump_buffer_expires():
    sim = make_sim(spawn=(0.0, -200.0), abilities=())
    sim.step(JUMP)
    run_until(sim, lambda s: s.player.on_ground, HOLD_JUMP)
    run(sim, 0.2, HOLD_JUMP)
    assert sim.player.on_ground


# ---------------------------------------------------------------- frame rate


def _script_reference(steps):
    """Same input as the frame-driven runs, applied step by step."""
    sim = make_sim(abilities=())
    held = Controls(move_x=1, jump_held=True)
    sim.step(Controls(move_x=1, jump_held=True, jump_pressed=True))
    for _ in range(steps - 1):
        sim.step(held)
    return sim


def _player_state(sim):
    p = sim.player
    return (p.x, p.y, p.vx, p.vy, p.on_ground)


@pytest.mark.parametrize("fps", [30, 60, 144, "jitter"])
def test_advance_matches_fixed_steps_at_any_frame_rate(fps):
    sim = make_sim(abilities=())
    rng = random.Random(7)
    held = Controls(move_x=1, jump_held=True)
    elapsed, first = 0.0, True
    while elapsed < 1.0:
        frame_dt = rng.uniform(0.002, 0.05) if fps == "jitter" else 1.0 / fps
        sim.advance(frame_dt, Controls(move_x=1, jump_held=True, jump_pressed=first) if first else held)
        elapsed += frame_dt
        first = False
    # Same number of steps as the elapsed time implies (within one step)...
    assert abs(sim.step_count - elapsed / FIXED_DT) <= 1
    # ...and exactly the same state as stepping the same input directly.
    assert _player_state(sim) == _player_state(_script_reference(sim.step_count))


def test_press_in_a_frame_too_short_for_a_step_is_not_lost():
    sim = make_sim()
    assert sim.advance(FIXED_DT / 3, JUMP) == 0
    assert sim.player.on_ground
    assert sim.advance(FIXED_DT / 3, HOLD_JUMP) == 0
    assert sim.advance(FIXED_DT / 2, HOLD_JUMP) == 1
    assert sim.player.vy < 0


def test_press_is_consumed_by_only_one_step_per_frame():
    sim = make_sim()
    sim.advance(4 * FIXED_DT, JUMP)
    assert sim.step_count == 4
    # Had the press repeated, the later steps would have used the double jump.
    assert sim.player.air_jumps_left == CFG.air_jumps


def test_long_frames_are_clamped():
    sim = make_sim()
    assert sim.advance(10.0, IDLE) == steps_for(0.25)
