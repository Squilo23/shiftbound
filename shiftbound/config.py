"""Tunable parameters.

Units: distances in pixels, times in seconds, speeds in px/s, accelerations in
px/s^2. The y axis points down, so negative vertical speed means moving up.
"""

from __future__ import annotations

from dataclasses import dataclass

# The simulation always advances in steps of exactly this length, whatever the
# display frame rate is. See Simulation.advance().
FIXED_DT = 1.0 / 120.0

# Longest frame the simulation will try to catch up on (e.g. after a debugger
# pause or a window drag); anything beyond this is dropped.
MAX_FRAME_TIME = 0.25


@dataclass(frozen=True)
class PlayerConfig:
    """Every movement, ability and health parameter of the player.

    Frozen so a config can be shared safely; derive variants with
    dataclasses.replace(config, field=value).
    """

    # Body
    width: float = 24.0
    height: float = 40.0
    slide_height: float = 20.0

    # Horizontal movement
    run_speed: float = 300.0
    ground_accel: float = 3000.0
    ground_decel: float = 3600.0
    air_accel: float = 1800.0

    # Gravity and jumping
    gravity: float = 2400.0
    max_fall_speed: float = 900.0
    jump_speed: float = 720.0  # apex ~ jump_speed^2 / (2 * gravity) = 108 px
    jump_cut_multiplier: float = 0.45  # upward speed kept when jump is released early
    coyote_time: float = 0.08  # grace period to jump after walking off a ledge
    jump_buffer_time: float = 0.10  # a jump pressed this early before landing still fires

    # Double jump
    air_jumps: int = 1
    air_jump_speed: float = 620.0

    # Wall jump / wall slide
    wall_jump_speed_x: float = 330.0
    wall_jump_speed_y: float = 660.0
    wall_jump_lock_time: float = 0.15  # horizontal input ignored right after a wall jump
    wall_slide_max_speed: float = 150.0

    # Air dash
    dash_speed: float = 800.0
    dash_duration: float = 0.15
    dash_end_velocity_scale: float = 0.35

    # Slide
    slide_speed: float = 460.0
    slide_duration: float = 0.35
    crawl_speed: float = 120.0  # speed while kept low under a ceiling after a slide

    # Health
    max_health: int = 5
    hazard_damage: int = 1
    invulnerability_time: float = 1.0
    respawn_delay: float = 1.0
