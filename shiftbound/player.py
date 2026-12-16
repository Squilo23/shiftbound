"""Player state and the rules that move it, one fixed step at a time.

Pure Python (no pygame), so it runs headless in tests.
"""

from __future__ import annotations

import math
from collections.abc import Iterable

from .abilities import ALL_ABILITIES, Ability
from .config import PlayerConfig
from .controls import Controls
from .geometry import Rect, sweep_x, sweep_y
from .world import World


def approach(value: float, target: float, max_delta: float) -> float:
    """Move `value` toward `target` by at most `max_delta`."""
    if value < target:
        return min(value + max_delta, target)
    return max(value - max_delta, target)


def _countdown(timer: float, dt: float) -> float:
    timer -= dt
    return timer if timer > 1e-9 else 0.0


def _touches_any(rect: Rect, solids: Iterable[Rect]) -> bool:
    return any(rect.overlaps(s) for s in solids)


class Player:
    """The player character.

    Position (x, y) is the top-left of the hitbox. Timers hold seconds
    remaining and count down to 0. Abilities are a plain set the player owns;
    they persist through death and reset.
    """

    def __init__(
        self,
        config: PlayerConfig,
        spawn: tuple[float, float],
        abilities: Iterable[Ability] = ALL_ABILITIES,
    ) -> None:
        self.config = config
        self.abilities: set[Ability] = set(abilities)
        self.respawn(spawn)

    # ------------------------------------------------------------------ abilities

    def has(self, ability: Ability) -> bool:
        return ability in self.abilities

    def toggle_ability(self, ability: Ability) -> bool:
        """Flip ownership of `ability`; returns whether it is now enabled."""
        if ability in self.abilities:
            self.abilities.discard(ability)
            return False
        self.abilities.add(ability)
        return True

    # ------------------------------------------------------------- derived state

    @property
    def rect(self) -> Rect:
        return Rect(self.x, self.y, self.width, self.height)

    @property
    def is_dashing(self) -> bool:
        return self.dash_timer > 0

    @property
    def is_sliding(self) -> bool:
        return self.slide_timer > 0

    @property
    def is_invulnerable(self) -> bool:
        return self.invulnerable_timer > 0

    # ------------------------------------------------------------ life and death

    def respawn(self, spawn: tuple[float, float]) -> None:
        """Restore everything except ability ownership, feet at `spawn`."""
        cfg = self.config
        self.width = cfg.width
        self.height = cfg.height
        self.x = spawn[0] - cfg.width / 2
        self.y = spawn[1] - cfg.height
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.wall_dir = 0  # -1/+1 when touching a wall on that side while airborne
        self.crouched = False
        self.jump_rising = False  # still rising from a jump (for variable jump height)
        self.air_jumps_left = cfg.air_jumps
        self.dash_available = True
        self.dash_dir = (0.0, 0.0)
        self.health = cfg.max_health
        self.dead = False
        self.coyote_timer = 0.0
        self.jump_buffer_timer = 0.0
        self.wall_jump_lock_timer = 0.0
        self.dash_timer = 0.0
        self.slide_timer = 0.0
        self.invulnerable_timer = 0.0
        self.death_timer = 0.0

    def take_damage(self, amount: int) -> bool:
        """Apply damage unless dead or invulnerable. Returns whether it was applied."""
        if self.dead or self.is_invulnerable or amount <= 0:
            return False
        self.health = max(0, self.health - amount)
        if self.health == 0:
            self.kill()
        else:
            self.invulnerable_timer = self.config.invulnerability_time
        return True

    def kill(self) -> None:
        if self.dead:
            return
        self.health = 0
        self.dead = True
        self.death_timer = self.config.respawn_delay
        self.vx = self.vy = 0.0
        self.dash_timer = 0.0
        self.slide_timer = 0.0

    # --------------------------------------------------------------- simulation

    def update(self, controls: Controls, world: World, dt: float) -> None:
        """Advance the player by one fixed step."""
        if self.dead:
            self.death_timer = _countdown(self.death_timer, dt)
            return

        solids = world.solids
        self._tick_timers(dt)

        if controls.move_x and not (
            self.is_dashing or self.is_sliding or self.wall_jump_lock_timer > 0
        ):
            self.facing = 1 if controls.move_x > 0 else -1

        self._try_dash(controls)
        self._try_slide(controls)
        jump_requested = controls.jump_pressed or self.jump_buffer_timer > 0
        if controls.jump_pressed:
            self.jump_buffer_timer = self.config.jump_buffer_time
        if jump_requested and not self.is_dashing and self._try_jump(solids):
            self.jump_buffer_timer = 0.0

        self._integrate_velocity(controls, dt)
        self._move(solids, dt)
        self.refresh_contacts(solids)
        self._update_posture(solids)
        self._apply_world_damage(world)

    def refresh_contacts(self, solids: Iterable[Rect]) -> None:
        """Recompute ground and wall contact from the current position.

        Landing refills air jumps and the dash, and ends a dash early.
        """
        solids = list(solids)
        rect = self.rect
        self.on_ground = self.vy >= 0 and _touches_any(rect.moved(0, 1), solids)
        if self.on_ground:
            self.wall_dir = 0
            self.coyote_timer = self.config.coyote_time
            self.air_jumps_left = self.config.air_jumps
            self.dash_available = True
            self.jump_rising = False
            if self.is_dashing:
                self._end_dash()
        elif _touches_any(rect.moved(1, 0), solids):
            self.wall_dir = 1
        elif _touches_any(rect.moved(-1, 0), solids):
            self.wall_dir = -1
        else:
            self.wall_dir = 0

    # ------------------------------------------------------------------ helpers

    def _tick_timers(self, dt: float) -> None:
        self.jump_buffer_timer = _countdown(self.jump_buffer_timer, dt)
        self.wall_jump_lock_timer = _countdown(self.wall_jump_lock_timer, dt)
        self.slide_timer = _countdown(self.slide_timer, dt)
        self.invulnerable_timer = _countdown(self.invulnerable_timer, dt)
        if not self.on_ground:
            self.coyote_timer = _countdown(self.coyote_timer, dt)
        if self.is_dashing:
            self.dash_timer = _countdown(self.dash_timer, dt)
            if not self.is_dashing:
                self._end_dash()

    def _try_dash(self, controls: Controls) -> None:
        if not (
            controls.dash_pressed
            and self.has(Ability.AIR_DASH)
            and not self.on_ground
            and self.dash_available
            and not self.is_dashing
        ):
            return
        dx, dy = float(controls.move_x), float(controls.move_y)
        if dx == 0 and dy == 0:
            dx = float(self.facing)
        length = math.hypot(dx, dy)
        self.dash_dir = (dx / length, dy / length)
        self.dash_timer = self.config.dash_duration
        self.dash_available = False
        self.jump_rising = False
        if dx:
            self.facing = 1 if dx > 0 else -1

    def _end_dash(self) -> None:
        self.dash_timer = 0.0
        scale = self.config.dash_end_velocity_scale
        self.vx *= scale
        self.vy *= scale

    def _try_slide(self, controls: Controls) -> None:
        if not (
            controls.slide_pressed
            and self.has(Ability.SLIDE)
            and self.on_ground
            and not self.is_sliding
        ):
            return
        if controls.move_x:
            self.facing = 1 if controls.move_x > 0 else -1
        self.slide_timer = self.config.slide_duration
        if not self.crouched:
            self._set_height(self.config.slide_height)
            self.crouched = True

    def _try_jump(self, solids: list[Rect]) -> bool:
        """Jump if possible, in priority order: ground (or coyote), wall, air."""
        cfg = self.config
        if self.crouched and not self._can_stand(solids):
            return False
        if self.on_ground or self.coyote_timer > 0:
            self.vy = -cfg.jump_speed
            self.coyote_timer = 0.0
        elif self.wall_dir != 0 and self.has(Ability.WALL_JUMP):
            self.vx = -self.wall_dir * cfg.wall_jump_speed_x
            self.vy = -cfg.wall_jump_speed_y
            self.facing = -self.wall_dir
            self.wall_jump_lock_timer = cfg.wall_jump_lock_time
        elif self.air_jumps_left > 0 and self.has(Ability.DOUBLE_JUMP):
            self.air_jumps_left -= 1
            self.vy = -cfg.air_jump_speed
        else:
            return False
        if self.crouched:
            self._set_height(cfg.height)
            self.crouched = False
        self.slide_timer = 0.0
        self.on_ground = False
        self.jump_rising = True
        return True

    def _integrate_velocity(self, controls: Controls, dt: float) -> None:
        cfg = self.config
        if self.is_dashing:
            self.vx = self.dash_dir[0] * cfg.dash_speed
            self.vy = self.dash_dir[1] * cfg.dash_speed
            return

        if self.is_sliding:
            self.vx = self.facing * cfg.slide_speed
        elif self.wall_jump_lock_timer <= 0:  # during the lock, keep wall-jump momentum
            target = controls.move_x * (cfg.crawl_speed if self.crouched else cfg.run_speed)
            if not self.on_ground:
                rate = cfg.air_accel
            elif controls.move_x:
                rate = cfg.ground_accel
            else:
                rate = cfg.ground_decel
            self.vx = approach(self.vx, target, rate * dt)

        if self.jump_rising:
            if self.vy >= 0:
                self.jump_rising = False
            elif not controls.jump_held:
                self.vy *= cfg.jump_cut_multiplier
                self.jump_rising = False

        self.vy = min(self.vy + cfg.gravity * dt, cfg.max_fall_speed)

        if (
            self.wall_dir != 0
            and controls.move_x == self.wall_dir
            and self.has(Ability.WALL_JUMP)
        ):
            self.vy = min(self.vy, cfg.wall_slide_max_speed)

    def _move(self, solids: list[Rect], dt: float) -> None:
        self.x, hit_x = sweep_x(self.rect, self.vx * dt, solids)
        if hit_x:
            self.vx = 0.0
        self.y, hit_y = sweep_y(self.rect, self.vy * dt, solids)
        if hit_y:
            self.vy = 0.0
            self.jump_rising = False

    def _update_posture(self, solids: list[Rect]) -> None:
        if self.is_sliding and not self.on_ground:
            self.slide_timer = 0.0  # slid off a ledge
        if self.crouched and not self.is_sliding and self._can_stand(solids):
            self._set_height(self.config.height)
            self.crouched = False

    def _apply_world_damage(self, world: World) -> None:
        rect = self.rect
        if _touches_any(rect, world.hazards):
            self.take_damage(self.config.hazard_damage)
        if world.kill_y is not None and rect.top > world.kill_y:
            self.kill()

    def _set_height(self, height: float) -> None:
        """Resize the hitbox keeping the feet in place."""
        bottom = self.y + self.height
        self.height = height
        self.y = bottom - height

    def _can_stand(self, solids: list[Rect]) -> bool:
        h = self.config.height
        standing = Rect(self.x, self.y + self.height - h, self.width, h)
        return not _touches_any(standing, solids)
