import pytest

from shiftbound.abilities import Ability
from shiftbound.config import PlayerConfig
from shiftbound.controls import Controls
from shiftbound.geometry import Rect

from support import IDLE, JUMP, RIGHT, make_sim, press, run, run_until

CFG = PlayerConfig()
HAZARD_AT_SPAWN = Rect(-50.0, -10.0, 100.0, 10.0)


def test_player_starts_with_full_health():
    sim = make_sim()
    assert sim.player.health == CFG.max_health
    assert not sim.player.dead


def test_hazard_contact_damages_then_grants_invulnerability():
    sim = make_sim(hazards=[HAZARD_AT_SPAWN])
    p = sim.player
    sim.step(IDLE)
    assert p.health == CFG.max_health - CFG.hazard_damage
    assert p.is_invulnerable
    run(sim, CFG.invulnerability_time - 0.1)  # still standing in the hazard
    assert p.health == CFG.max_health - CFG.hazard_damage
    run(sim, 0.2)
    assert p.health == CFG.max_health - 2 * CFG.hazard_damage


def test_hazard_damage_is_configurable():
    sim = make_sim(hazards=[HAZARD_AT_SPAWN], hazard_damage=2)
    sim.step(IDLE)
    assert sim.player.health == CFG.max_health - 2


def test_damage_is_ignored_while_invulnerable():
    p = make_sim().player
    assert p.take_damage(1) is True
    assert p.take_damage(1) is False
    assert p.health == CFG.max_health - 1


def test_health_reaching_zero_kills_the_player():
    p = make_sim().player
    p.take_damage(CFG.max_health)
    assert p.dead
    assert p.health == 0
    assert p.take_damage(1) is False


def test_dead_player_is_frozen_and_ignores_input():
    sim = make_sim()
    p = sim.player
    run(sim, 0.3, RIGHT)
    p.kill()
    position = (p.x, p.y)
    run(sim, CFG.respawn_delay / 2, Controls(move_x=1, jump_pressed=True, jump_held=True, dash_pressed=True))
    assert p.dead
    assert (p.x, p.y) == position
    assert (p.vx, p.vy) == (0.0, 0.0)


def test_player_respawns_automatically_after_the_delay():
    sim = make_sim(spawn=(0.0, 0.0))
    p = sim.player
    run(sim, 0.5, RIGHT)
    p.take_damage(CFG.max_health)
    steps = run_until(sim, lambda s: not s.player.dead)
    assert steps == pytest.approx(CFG.respawn_delay / sim.dt, abs=1)
    assert p.health == CFG.max_health
    assert p.rect.center[0] == pytest.approx(0.0)
    assert p.rect.bottom == pytest.approx(0.0)
    assert p.on_ground


def test_manual_reset_restores_the_initial_state():
    sim = make_sim()
    p = sim.player
    run(sim, 0.3, RIGHT)
    sim.step(JUMP)
    sim.step(press(dash_pressed=True, move_x=1))
    p.take_damage(2)
    assert p.is_dashing and not p.dash_available and p.is_invulnerable

    sim.reset()
    fresh = make_sim().player
    for attr in (
        "x", "y", "vx", "vy", "width", "height", "facing", "on_ground", "wall_dir",
        "crouched", "air_jumps_left", "dash_available", "health", "dead",
        "coyote_timer", "jump_buffer_timer", "dash_timer", "slide_timer", "invulnerable_timer",
    ):
        assert getattr(p, attr) == getattr(fresh, attr), attr


def test_reset_revives_a_dead_player():
    sim = make_sim()
    sim.player.kill()
    sim.reset()
    assert not sim.player.dead
    assert sim.player.health == CFG.max_health


def test_owned_abilities_survive_death_and_reset():
    owned = {Ability.DOUBLE_JUMP, Ability.SLIDE}
    sim = make_sim(abilities=owned)
    sim.player.kill()
    run_until(sim, lambda s: not s.player.dead)
    assert sim.player.abilities == owned
    sim.reset()
    assert sim.player.abilities == owned


def test_falling_below_the_kill_plane_is_fatal():
    sim = make_sim(floor=False, kill_y=200.0)
    run_until(sim, lambda s: s.player.dead, max_seconds=1.0)
    assert sim.player.health == 0
