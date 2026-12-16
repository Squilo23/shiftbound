"""The pygame application: window, keyboard input, debug keys and main loop."""

from __future__ import annotations

import pygame

from .abilities import Ability
from .controls import Controls
from .render import Renderer
from .simulation import Simulation
from .world import bench_world, floor_world

SCREEN_SIZE = (960, 540)
FPS_CAP = 60

LEFT_KEYS = (pygame.K_LEFT, pygame.K_a)
RIGHT_KEYS = (pygame.K_RIGHT, pygame.K_d)
UP_KEYS = (pygame.K_UP, pygame.K_w)
DOWN_KEYS = (pygame.K_DOWN, pygame.K_s)
JUMP_KEYS = (pygame.K_SPACE, pygame.K_z)
DASH_KEYS = (pygame.K_LSHIFT, pygame.K_x)
SLIDE_KEYS = (pygame.K_LCTRL, pygame.K_c)

# Temporary debug controls for manual testing.
ABILITY_TOGGLE_KEYS = dict(zip((pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4), Ability))
BENCH_KEY = pygame.K_b
HURT_KEY = pygame.K_h
KILL_KEY = pygame.K_k
RESET_KEY = pygame.K_r


class Game:
    def __init__(self) -> None:
        # Only the modules we use: no audio device is needed or opened.
        pygame.display.init()
        pygame.font.init()
        self.screen = pygame.display.set_mode(SCREEN_SIZE)
        pygame.display.set_caption("Shiftbound")
        self.clock = pygame.time.Clock()
        self.renderer = Renderer(self.screen)
        self.sim = Simulation(floor_world(), view_size=SCREEN_SIZE)
        self.bench_enabled = False
        self.running = True
        self._jump_pressed = False
        self._dash_pressed = False
        self._slide_pressed = False

    def run(self, max_frames: int | None = None) -> None:
        frames = 0
        try:
            while self.running and (max_frames is None or frames < max_frames):
                frame_dt = self.clock.tick(FPS_CAP) / 1000.0
                self.frame(frame_dt)
                frames += 1
        finally:
            pygame.quit()

    def frame(self, frame_dt: float) -> None:
        """Process input, advance the simulation by `frame_dt` seconds and draw."""
        for event in pygame.event.get():
            self.handle_event(event)
        self.sim.advance(frame_dt, self._read_controls())
        self.renderer.draw(self.sim, bench_enabled=self.bench_enabled, fps=self.clock.get_fps())
        pygame.display.flip()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            key = event.key
            if key == pygame.K_ESCAPE:
                self.running = False
            elif key in JUMP_KEYS:
                self._jump_pressed = True
            elif key in DASH_KEYS:
                self._dash_pressed = True
            elif key in SLIDE_KEYS:
                self._slide_pressed = True
            elif key in ABILITY_TOGGLE_KEYS:
                self.sim.player.toggle_ability(ABILITY_TOGGLE_KEYS[key])
            elif key == BENCH_KEY:
                self.toggle_bench()
            elif key == HURT_KEY:
                self.sim.player.take_damage(1)
            elif key == KILL_KEY:
                self.sim.player.kill()
            elif key == RESET_KEY:
                self.sim.reset()

    def toggle_bench(self) -> None:
        """Swap between the empty floor and the debug test bench (resets the player)."""
        self.bench_enabled = not self.bench_enabled
        self.sim.set_world(bench_world() if self.bench_enabled else floor_world())

    def _read_controls(self) -> Controls:
        keys = pygame.key.get_pressed()

        def held(group: tuple[int, ...]) -> bool:
            return any(keys[k] for k in group)

        controls = Controls(
            move_x=int(held(RIGHT_KEYS)) - int(held(LEFT_KEYS)),
            move_y=int(held(DOWN_KEYS)) - int(held(UP_KEYS)),
            # A tap shorter than one frame still counts as held for that frame.
            jump_held=held(JUMP_KEYS) or self._jump_pressed,
            jump_pressed=self._jump_pressed,
            dash_pressed=self._dash_pressed,
            slide_pressed=self._slide_pressed,
        )
        self._jump_pressed = self._dash_pressed = self._slide_pressed = False
        return controls
