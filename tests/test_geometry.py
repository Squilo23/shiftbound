from shiftbound.geometry import Rect, sweep_x, sweep_y

BOX = Rect(0.0, 0.0, 10.0, 10.0)


def test_rects_sharing_an_edge_do_not_overlap():
    assert not BOX.overlaps(Rect(10.0, 0.0, 5.0, 5.0))
    assert not BOX.overlaps(Rect(0.0, 10.0, 5.0, 5.0))
    assert BOX.overlaps(Rect(9.5, 9.5, 5.0, 5.0))


def test_moved_returns_offset_copy():
    assert BOX.moved(3.0, -2.0) == Rect(3.0, -2.0, 10.0, 10.0)
    assert BOX.center == (5.0, 5.0)


def test_sweep_x_stops_flush_against_wall_in_both_directions():
    right_wall = Rect(50.0, -20.0, 10.0, 50.0)
    left_wall = Rect(-30.0, -20.0, 10.0, 50.0)
    assert sweep_x(BOX, 100.0, [right_wall]) == (40.0, True)
    assert sweep_x(BOX, -100.0, [left_wall]) == (-20.0, True)


def test_sweep_x_free_movement_reports_no_hit():
    assert sweep_x(BOX, 25.0, [Rect(100.0, 0.0, 10.0, 10.0)]) == (25.0, False)
    assert sweep_x(BOX, 0.0, [Rect(10.0, 0.0, 10.0, 10.0)]) == (0.0, False)


def test_sweep_y_lands_flush_and_hits_ceiling():
    floor = Rect(-100.0, 30.0, 200.0, 10.0)
    ceiling = Rect(-100.0, -40.0, 200.0, 10.0)
    assert sweep_y(BOX, 500.0, [floor]) == (20.0, True)
    assert sweep_y(BOX, -500.0, [ceiling]) == (-30.0, True)


def test_sweep_does_not_tunnel_through_thin_solid_at_extreme_speed():
    thin_wall = Rect(200.0, -50.0, 0.5, 100.0)
    thin_floor = Rect(-50.0, 300.0, 100.0, 0.5)
    assert sweep_x(BOX, 1_000_000.0, [thin_wall]) == (190.0, True)
    assert sweep_y(BOX, 1_000_000.0, [thin_floor]) == (290.0, True)


def test_sweep_stops_at_nearest_solid_regardless_of_order():
    near, far = Rect(30.0, 0.0, 5.0, 10.0), Rect(60.0, 0.0, 5.0, 10.0)
    assert sweep_x(BOX, 100.0, [far, near]) == (20.0, True)
    assert sweep_x(BOX, 100.0, [near, far]) == (20.0, True)


def test_surface_touched_along_perpendicular_edge_does_not_block():
    # Box resting on two floor tiles: sliding across the seam is not blocked.
    tiles = [Rect(-100.0, 10.0, 105.0, 10.0), Rect(5.0, 10.0, 100.0, 10.0)]
    assert sweep_x(BOX, 50.0, tiles) == (50.0, False)


def test_solids_behind_or_overlapping_are_ignored():
    behind = Rect(-40.0, 0.0, 10.0, 10.0)
    embedded = Rect(5.0, 0.0, 10.0, 10.0)  # already overlapping: lets the box escape
    assert sweep_x(BOX, 30.0, [behind, embedded]) == (30.0, False)
