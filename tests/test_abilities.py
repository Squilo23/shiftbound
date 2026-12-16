import math

import pytest

from shiftbound.abilities import ALL_ABILITIES, Ability
from shiftbound.config import PlayerConfig
from shiftbound.controls import Controls
from shiftbound.geometry import Rect

from support import HOLD_JUMP, IDLE, JUMP, LEFT, RIGHT, make_sim, press, run, run_until

CFG = PlayerConfig()
DOUBLE_JUMP, WALL_JUMP, AIR_DASH, SLIDE = (
    Ability.DOUBLE_JUMP,
    Ability.WALL_JUMP,
    Ability.AIR_DASH,
    Ability.SLIDE,
)

WALL = Rect(40.0, -400.0, 32.0, 400.0)  # tall wall whose left face is 28 px right of the player
LOW_BLOCK = Rect(60.0, -300.0, 120.0, 272.0)  # bottom 28 px up: below standing (40), above slide (20)
JUMP_RIGHT = Controls(move_x=1, jump_pressed=True, jump_held=True)
HOLD_RIGHT_JUMP = Controls(move_x=1, jump_held=True)


def falling(sim):
    return not sim.player.on_ground and sim.player.vy > 0


def jump_until_falling(sim):
    sim.step(JUMP)
    run_until(sim, falling, HOLD_JUMP)


def reach_wall(sim):
    """Jump at the wall on the right and stay against it until falling."""
    sim.step(JUMP_RIGHT)
    run_until(sim, lambda s: s.player.wall_dir == 1 and falling(s), HOLD_RIGHT_JUMP)


def airborne_sim(**kwargs):
    """Player falling in open space, with nothing to stand on."""
    sim = make_sim(floor=False, spawn=(0.0, -500.0), **kwargs)
    sim.step(IDLE)
    return sim


# ---------------------------------------------------------------- double jump


def test_double_jump_gives_exactly_one_extra_jump():
    sim = make_sim(abilities={DOUBLE_JUMP})
    p = sim.player
    jump_until_falling(sim)
    sim.step(JUMP)
    assert p.vy < 0
    assert p.air_jumps_left == 0
    run_until(sim, falling, HOLD_JUMP)
    sim.step(JUMP)
    assert p.vy > 0


def test_no_double_jump_when_disabled():
    sim = make_sim(abilities=())
    jump_until_falling(sim)
    sim.step(JUMP)
    assert sim.player.vy > 0


def test_double_jump_refills_on_landing():
    sim = make_sim(abilities={DOUBLE_JUMP})
    jump_until_falling(sim)
    sim.step(JUMP)
    run_until(sim, lambda s: s.player.on_ground)
    assert sim.player.air_jumps_left == CFG.air_jumps
    jump_until_falling(sim)
    sim.step(JUMP)
    assert sim.player.vy < 0


def test_number_of_air_jumps_is_configurable():
    sim = make_sim(abilities={DOUBLE_JUMP}, air_jumps=2)
    jump_until_falling(sim)
    for _ in range(2):
        sim.step(JUMP)
        assert sim.player.vy < 0
        run_until(sim, falling, HOLD_JUMP)
    sim.step(JUMP)
    assert sim.player.vy > 0


# ------------------------------------------------------------------ wall jump


def test_wall_jump_pushes_away_from_wall_and_up():
    sim = make_sim([WALL], abilities={WALL_JUMP})
    reach_wall(sim)
    sim.step(JUMP_RIGHT)
    p = sim.player
    assert p.vx == -CFG.wall_jump_speed_x
    assert p.vy < 0
    assert p.facing == -1
    assert p.rect.right < WALL.left


def test_wall_jump_briefly_ignores_input_toward_the_wall():
    sim = make_sim([WALL], abilities={WALL_JUMP})
    reach_wall(sim)
    sim.step(JUMP_RIGHT)
    run(sim, CFG.wall_jump_lock_time * 0.6, HOLD_RIGHT_JUMP)
    assert sim.player.vx == -CFG.wall_jump_speed_x
    run(sim, CFG.wall_jump_lock_time, HOLD_RIGHT_JUMP)
    assert sim.player.vx > -CFG.wall_jump_speed_x


def test_no_wall_jump_when_disabled():
    sim = make_sim([WALL], abilities=())
    reach_wall(sim)
    sim.step(JUMP_RIGHT)
    assert sim.player.vx >= 0
    assert sim.player.vy > 0


def test_double_jump_still_works_against_a_wall_without_wall_jump():
    sim = make_sim([WALL], abilities={DOUBLE_JUMP})
    reach_wall(sim)
    sim.step(JUMP_RIGHT)
    assert sim.player.vy < 0
    assert sim.player.vx == 0
    assert sim.player.air_jumps_left == 0


def test_wall_jump_takes_priority_over_double_jump():
    sim = make_sim([WALL], abilities={DOUBLE_JUMP, WALL_JUMP})
    reach_wall(sim)
    sim.step(JUMP_RIGHT)
    assert sim.player.vx < 0
    assert sim.player.air_jumps_left == CFG.air_jumps


@pytest.mark.parametrize("enabled", [True, False])
def test_wall_slide_caps_fall_speed_only_with_wall_jump(enabled):
    tall_wall = Rect(40.0, -400.0, 32.0, 4000.0)
    sim = make_sim([tall_wall], floor=False, spawn=(0.0, -100.0), abilities={WALL_JUMP} if enabled else ())
    run(sim, 1.0, RIGHT)
    assert sim.player.wall_dir == 1
    if enabled:
        assert sim.player.vy == CFG.wall_slide_max_speed
    else:
        assert sim.player.vy > CFG.wall_slide_max_speed


def test_no_wall_slide_without_holding_toward_the_wall():
    tall_wall = Rect(40.0, -400.0, 32.0, 4000.0)
    sim = make_sim([tall_wall], floor=False, spawn=(28.0, -100.0), abilities={WALL_JUMP})
    run(sim, 0.5, IDLE)
    assert sim.player.wall_dir == 1
    assert sim.player.vy > CFG.wall_slide_max_speed


# ------------------------------------------------------------------- air dash

EIGHT_DIRECTIONS = [(1, 0), (-1, 0), (0, -1), (0, 1), (1, -1), (-1, -1), (1, 1), (-1, 1)]


@pytest.mark.parametrize("dx,dy", EIGHT_DIRECTIONS)
def test_dash_in_eight_directions_at_constant_speed(dx, dy):
    sim = airborne_sim(abilities={AIR_DASH})
    sim.step(press(dash_pressed=True, move_x=dx, move_y=dy))
    p = sim.player
    length = math.hypot(dx, dy)
    assert p.is_dashing
    assert p.vx == pytest.approx(dx / length * CFG.dash_speed)
    assert p.vy == pytest.approx(dy / length * CFG.dash_speed)
    assert math.hypot(p.vx, p.vy) == pytest.approx(CFG.dash_speed)


def test_dash_without_direction_goes_where_the_player_faces():
    sim = airborne_sim(abilities={AIR_DASH})
    run(sim, 0.05, LEFT)
    sim.step(press(dash_pressed=True))
    assert sim.player.vx == -CFG.dash_speed
    assert sim.player.vy == 0


def test_dash_ignores_gravity_and_covers_expected_distance():
    sim = airborne_sim(abilities={AIR_DASH})
    p = sim.player
    x0, y0 = p.x, p.y
    sim.step(press(dash_pressed=True, move_x=1))
    while p.is_dashing:
        assert p.y == y0
        sim.step(IDLE)
    expected = CFG.dash_speed * CFG.dash_duration
    assert p.x - x0 == pytest.approx(expected, abs=CFG.dash_speed * sim.dt)


def test_dash_ends_with_scaled_down_velocity():
    sim = airborne_sim(abilities={AIR_DASH}, air_accel=0.0)
    sim.step(press(dash_pressed=True, move_x=1))
    run_until(sim, lambda s: not s.player.is_dashing)
    assert sim.player.vx == pytest.approx(CFG.dash_speed * CFG.dash_end_velocity_scale)


def test_one_dash_per_airtime_refilled_on_landing():
    sim = make_sim(abilities={AIR_DASH})
    p = sim.player
    sim.step(JUMP)
    sim.step(press(dash_pressed=True, move_x=1))
    assert p.is_dashing
    run_until(sim, lambda s: not s.player.is_dashing)
    sim.step(press(dash_pressed=True, move_x=-1))
    assert not p.is_dashing
    assert not p.dash_available
    run_until(sim, lambda s: s.player.on_ground)
    assert p.dash_available
    sim.step(JUMP)
    sim.step(press(dash_pressed=True, move_x=-1))
    assert p.is_dashing


def test_cannot_dash_on_the_ground():
    sim = make_sim(abilities={AIR_DASH})
    sim.step(press(dash_pressed=True, move_x=1))
    assert not sim.player.is_dashing
    assert sim.player.vx <= CFG.run_speed


def test_no_dash_when_disabled():
    sim = airborne_sim(abilities=())
    sim.step(press(dash_pressed=True, move_x=1))
    assert not sim.player.is_dashing
    assert sim.player.vx <= CFG.run_speed


def test_landing_ends_a_downward_dash_early():
    sim = make_sim(spawn=(0.0, -30.0), abilities={AIR_DASH})
    sim.step(IDLE)
    sim.step(press(dash_pressed=True, move_x=1, move_y=1))
    steps = run_until(sim, lambda s: s.player.on_ground)
    assert steps < CFG.dash_duration / sim.dt
    assert not sim.player.is_dashing


def test_disabling_dash_mid_dash_lets_it_finish():
    sim = airborne_sim(abilities={AIR_DASH})
    sim.step(press(dash_pressed=True, move_x=1))
    sim.player.toggle_ability(AIR_DASH)
    sim.step(IDLE)
    assert sim.player.is_dashing
    assert sim.player.vx == CFG.dash_speed


# ---------------------------------------------------------------------- slide


def slide_toward_block(sim, seconds=2.0):
    sim.step(press(slide_pressed=True, move_x=1))
    run(sim, seconds, RIGHT)


def test_standing_player_is_blocked_by_low_obstacle():
    sim = make_sim([LOW_BLOCK], abilities=())
    run(sim, 2.0, RIGHT)
    assert sim.player.rect.right == pytest.approx(LOW_BLOCK.left)


def test_slide_passes_under_low_obstacle():
    sim = make_sim([LOW_BLOCK], abilities={SLIDE})
    slide_toward_block(sim)
    p = sim.player
    assert p.rect.left > LOW_BLOCK.right
    assert not p.crouched
    assert p.height == CFG.height


def test_no_slide_when_disabled():
    sim = make_sim([LOW_BLOCK], abilities=())
    slide_toward_block(sim)
    assert sim.player.rect.right == pytest.approx(LOW_BLOCK.left)
    assert sim.player.height == CFG.height


def test_slide_lowers_hitbox_keeping_feet_in_place():
    sim = make_sim(abilities={SLIDE})
    sim.step(press(slide_pressed=True))
    p = sim.player
    assert p.is_sliding and p.crouched
    assert p.height == CFG.slide_height
    assert p.rect.bottom == pytest.approx(0.0)
    assert p.vx == CFG.slide_speed


def test_player_stands_up_after_slide_in_the_open():
    sim = make_sim(abilities={SLIDE})
    sim.step(press(slide_pressed=True))
    run(sim, CFG.slide_duration + 0.02)
    p = sim.player
    assert not p.is_sliding and not p.crouched
    assert p.height == CFG.height
    assert p.rect.bottom == pytest.approx(0.0)


def test_player_stays_low_under_a_ceiling_then_stands_once_clear():
    tunnel = Rect(60.0, -300.0, 400.0, 272.0)  # longer than one slide carries the player
    sim = make_sim([tunnel], abilities={SLIDE})
    sim.step(press(slide_pressed=True, move_x=1))
    run(sim, 1.0, IDLE)
    p = sim.player
    assert p.rect.right > tunnel.left and p.rect.left < tunnel.right  # under the tunnel
    assert p.crouched and not p.is_sliding
    assert p.height == CFG.slide_height
    run(sim, 0.1, RIGHT)
    assert p.vx == CFG.crawl_speed
    run(sim, 3.0, RIGHT)
    assert not p.crouched and p.rect.left > tunnel.right


def test_cannot_jump_without_headroom():
    sim = make_sim([LOW_BLOCK], abilities={SLIDE})
    sim.step(press(slide_pressed=True, move_x=1))
    run(sim, 1.0, IDLE)
    sim.step(JUMP)
    p = sim.player
    assert p.on_ground and p.crouched
    assert p.vy == 0


def test_jump_cancels_slide_in_the_open():
    sim = make_sim(abilities={SLIDE})
    sim.step(press(slide_pressed=True))
    sim.step(JUMP)
    p = sim.player
    assert p.vy < 0
    assert not p.is_sliding and not p.crouched
    assert p.height == CFG.height


def test_cannot_slide_in_the_air():
    sim = airborne_sim(abilities={SLIDE})
    sim.step(press(slide_pressed=True))
    assert not sim.player.is_sliding
    assert sim.player.height == CFG.height


# --------------------------------------------------------------- independence


def double_jump_happens(abilities):
    sim = make_sim(abilities=abilities)
    jump_until_falling(sim)
    sim.step(JUMP)
    return sim.player.vy < 0


def wall_jump_happens(abilities):
    sim = make_sim([WALL], abilities=abilities)
    reach_wall(sim)
    sim.step(JUMP_RIGHT)
    return sim.player.vx < 0


def air_dash_happens(abilities):
    sim = make_sim(abilities=abilities)
    sim.step(JUMP)
    sim.step(press(dash_pressed=True, move_x=1, jump_held=True))
    return sim.player.vx > CFG.run_speed


def slide_under_obstacle_happens(abilities):
    sim = make_sim([LOW_BLOCK], abilities=abilities)
    slide_toward_block(sim)
    return sim.player.rect.left > LOW_BLOCK.right


ABILITY_CHECKS = {
    DOUBLE_JUMP: double_jump_happens,
    WALL_JUMP: wall_jump_happens,
    AIR_DASH: air_dash_happens,
    SLIDE: slide_under_obstacle_happens,
}

by_name = pytest.mark.parametrize("ability", list(Ability), ids=lambda a: a.name)


@by_name
def test_ability_works_when_it_is_the_only_one_owned(ability):
    assert ABILITY_CHECKS[ability]({ability})


@by_name
def test_ability_works_with_all_others_owned(ability):
    assert ABILITY_CHECKS[ability](ALL_ABILITIES)


@by_name
def test_ability_is_unavailable_when_only_it_is_missing(ability):
    assert not ABILITY_CHECKS[ability](ALL_ABILITIES - {ability})


def test_toggling_an_ability_at_runtime():
    sim = make_sim()
    p = sim.player
    assert p.toggle_ability(DOUBLE_JUMP) is False
    assert p.abilities == ALL_ABILITIES - {DOUBLE_JUMP}
    jump_until_falling(sim)
    sim.step(JUMP)
    assert p.vy > 0
    run_until(sim, lambda s: s.player.on_ground)
    assert p.toggle_ability(DOUBLE_JUMP) is True
    jump_until_falling(sim)
    sim.step(JUMP)
    assert p.vy < 0
