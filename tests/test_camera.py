import pytest

from shiftbound.camera import Camera
from shiftbound.config import FIXED_DT

from support import IDLE, RIGHT, make_sim, run


def test_world_to_screen_puts_the_camera_point_at_view_center():
    cam = Camera(800, 600)
    cam.snap_to(100.0, 50.0)
    assert cam.world_to_screen(100.0, 50.0) == (400.0, 300.0)
    assert cam.world_to_screen(110.0, 40.0) == (410.0, 290.0)


def test_follow_moves_partway_then_converges():
    cam = Camera(800, 600, follow_rate=8.0)
    cam.follow(100.0, -40.0, FIXED_DT)
    assert 0.0 < cam.x < 100.0
    assert -40.0 < cam.y < 0.0
    for _ in range(240):
        cam.follow(100.0, -40.0, FIXED_DT)
    assert cam.x == pytest.approx(100.0, abs=0.01)
    assert cam.y == pytest.approx(-40.0, abs=0.01)


def test_follow_does_not_depend_on_update_rate():
    fast, slow = Camera(800, 600), Camera(800, 600)
    for _ in range(120):
        fast.follow(100.0, 0.0, 1 / 120)
    for _ in range(30):
        slow.follow(100.0, 0.0, 1 / 30)
    assert fast.x == pytest.approx(slow.x, rel=1e-9)


def test_simulation_camera_tracks_the_player():
    sim = make_sim()
    run(sim, 2.0, RIGHT)
    assert sim.camera.x < sim.player.rect.center[0]  # trails behind while moving
    run(sim, 1.0, IDLE)
    px, py = sim.player.rect.center
    assert sim.camera.x == pytest.approx(px, abs=1.0)
    assert sim.camera.y == pytest.approx(py, abs=1.0)


def test_reset_snaps_the_camera_to_the_player():
    sim = make_sim()
    run(sim, 1.0, RIGHT)
    sim.reset()
    assert (sim.camera.x, sim.camera.y) == sim.player.rect.center
