"""The headless game simulation: world, player and camera on a fixed timestep."""

from __future__ import annotations

from collections.abc import Iterable

from .abilities import ALL_ABILITIES, Ability
from .camera import Camera
from .config import FIXED_DT, MAX_FRAME_TIME, PlayerConfig
from .controls import Controls
from .player import Player
from .world import World


class Simulation:
    """Everything that evolves over time, with no dependency on pygame.

    `step()` advances exactly one fixed step. `advance()` is what a real-time
    loop calls once per rendered frame: it runs as many whole steps as the
    elapsed time allows, so behavior does not depend on the frame rate.
    """

    def __init__(
        self,
        world: World,
        config: PlayerConfig | None = None,
        abilities: Iterable[Ability] = ALL_ABILITIES,
        dt: float = FIXED_DT,
        view_size: tuple[float, float] = (960.0, 540.0),
    ) -> None:
        self.world = world
        self.config = config if config is not None else PlayerConfig()
        self.dt = dt
        self.player = Player(self.config, world.spawn, abilities)
        self.camera = Camera(*view_size)
        self.step_count = 0
        self._accumulator = 0.0
        self._carried = Controls()  # presses not yet consumed by a step
        self.reset()

    def reset(self) -> None:
        """Respawn the player (keeping owned abilities) and snap the camera to it."""
        self.player.respawn(self.world.spawn)
        self.player.refresh_contacts(self.world.solids)
        self.camera.snap_to(*self.player.rect.center)

    def set_world(self, world: World) -> None:
        self.world = world
        self.reset()

    def step(self, controls: Controls) -> None:
        self.player.update(controls, self.world, self.dt)
        if self.player.dead and self.player.death_timer <= 0:
            self.reset()
        self.camera.follow(*self.player.rect.center, self.dt)
        self.step_count += 1

    def advance(self, frame_dt: float, controls: Controls) -> int:
        """Run the fixed steps that fit in `frame_dt` (plus leftover time).

        Presses in `controls` go to the first step only. If the frame was too
        short to run any step, they are kept for the next call so none is lost.
        Returns the number of steps run.
        """
        self._accumulator += min(max(frame_dt, 0.0), MAX_FRAME_TIME)
        controls = controls.with_presses_from(self._carried)
        steps = 0
        # The small tolerance stops float error from turning, e.g., two 1/120 s
        # frames into 1 step + 1 step-minus-epsilon.
        while self._accumulator >= self.dt - 1e-9:
            self._accumulator -= self.dt
            self.step(controls)
            controls = controls.held_only()
            steps += 1
        self._carried = controls
        return steps
