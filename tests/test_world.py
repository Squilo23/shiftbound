import pytest

from shiftbound.simulation import Simulation
from shiftbound.world import bench_world, floor_world


@pytest.mark.parametrize("make_world", [floor_world, bench_world])
def test_spawn_is_clear_of_geometry_and_supported(make_world):
    world = make_world()
    sim = Simulation(world)
    rect = sim.player.rect
    assert not any(rect.overlaps(r) for r in world.solids + world.hazards)
    assert sim.player.on_ground


def test_floor_world_is_only_a_floor_with_a_kill_plane_below():
    world = floor_world()
    assert len(world.solids) == 1
    assert world.hazards == []
    assert world.kill_y is not None and world.kill_y > world.solids[0].bottom


def test_bench_world_adds_debug_shapes_to_the_floor():
    floor, bench = floor_world(), bench_world()
    assert floor.solids[0] in bench.solids
    assert len(bench.solids) > len(floor.solids)
    assert bench.hazards


def test_worlds_are_fresh_copies():
    bench_world().solids.clear()
    assert len(floor_world().solids) == 1
    assert len(bench_world().solids) > 1
