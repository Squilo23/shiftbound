"""Headless smoke tests of the pygame layer, using SDL's dummy video driver."""

import pytest

pygame = pytest.importorskip("pygame")

from shiftbound.abilities import Ability  # noqa: E402

FRAME = 1 / 60


@pytest.fixture
def game(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    from shiftbound.game import Game

    g = Game()
    yield g
    pygame.quit()


def tap(game, key):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    game.frame(FRAME)


def test_frames_advance_the_simulation_and_draw(game):
    for _ in range(30):
        game.frame(FRAME)
    assert abs(game.sim.step_count - 60) <= 1
    sampled = {tuple(game.screen.get_at((x, y))) for x in range(0, 960, 20) for y in range(0, 540, 20)}
    assert len(sampled) > 3  # background, grid, floor, player, HUD...


def test_jump_key_makes_the_player_jump(game):
    game.frame(FRAME)
    tap(game, pygame.K_SPACE)
    assert not game.sim.player.on_ground
    assert game.sim.player.vy < 0


def test_number_keys_toggle_abilities(game):
    player = game.sim.player
    for key, ability in zip((pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4), Ability):
        assert player.has(ability)
        tap(game, key)
        assert not player.has(ability)
        tap(game, key)
        assert player.has(ability)


def test_bench_key_swaps_worlds(game):
    tap(game, pygame.K_b)
    assert game.bench_enabled
    assert len(game.sim.world.solids) > 1 and game.sim.world.hazards
    tap(game, pygame.K_b)
    assert not game.bench_enabled
    assert len(game.sim.world.solids) == 1


def test_debug_hurt_kill_and_reset_keys(game):
    player = game.sim.player
    tap(game, pygame.K_h)
    assert player.health == player.config.max_health - 1
    tap(game, pygame.K_k)
    assert player.dead
    tap(game, pygame.K_r)
    assert not player.dead
    assert player.health == player.config.max_health


def test_escape_and_window_close_stop_the_game(game):
    tap(game, pygame.K_ESCAPE)
    assert not game.running
    game.running = True
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    game.frame(FRAME)
    assert not game.running


def test_main_runs_a_fixed_number_of_frames(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    from shiftbound.__main__ import main

    assert main(["--max-frames", "5"]) == 0
