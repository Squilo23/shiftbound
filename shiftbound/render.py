"""Draws a Simulation with pygame using flat placeholder shapes.

Rendering only reads simulation state; it never changes it.
"""

from __future__ import annotations

import math

import pygame

from .abilities import Ability
from .camera import Camera
from .geometry import Rect
from .player import Player
from .simulation import Simulation

BACKGROUND = (22, 25, 34)
GRID = (34, 38, 50)
GRID_SIZE = 64
SOLID = (110, 116, 130)
HAZARD = (229, 72, 77)
PLAYER = (76, 201, 240)
PLAYER_DASH = (255, 209, 102)
PLAYER_LOW = (247, 127, 0)
PLAYER_DEAD = (96, 44, 52)
EYE = (245, 245, 245)
TEXT = (220, 224, 232)
TEXT_DIM = (150, 156, 170)
TEXT_SHADOW = (8, 9, 14)
ON = (110, 220, 130)
OFF = (200, 95, 95)
HEALTH_EMPTY = (64, 52, 60)

CONTROLS_HINT = (
    "Move: arrows/AD   Aim dash: up-down/WS   Jump: Space/Z   Dash: LShift/X   Slide: LCtrl/C",
    "Debug: 1-4 toggle abilities   B test bench   H hurt   K kill   R reset   Esc quit",
)


class Renderer:
    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.font = pygame.font.Font(None, 22)
        self.big_font = pygame.font.Font(None, 48)

    def draw(self, sim: Simulation, *, bench_enabled: bool, fps: float) -> None:
        self.screen.fill(BACKGROUND)
        self._draw_grid(sim.camera)
        for solid in sim.world.solids:
            pygame.draw.rect(self.screen, SOLID, self._to_screen(sim.camera, solid))
        for hazard in sim.world.hazards:
            pygame.draw.rect(self.screen, HAZARD, self._to_screen(sim.camera, hazard))
        self._draw_player(sim.camera, sim.player)
        self._draw_hud(sim.player, bench_enabled, fps)

    # ------------------------------------------------------------------ world

    @staticmethod
    def _to_screen(camera: Camera, rect: Rect) -> pygame.Rect:
        left, top = camera.world_to_screen(rect.left, rect.top)
        right, bottom = camera.world_to_screen(rect.right, rect.bottom)
        # Round edges, not size, so adjacent shapes never show seams or jitter.
        x0, y0 = round(left), round(top)
        return pygame.Rect(x0, y0, round(right) - x0, round(bottom) - y0)

    def _draw_grid(self, camera: Camera) -> None:
        """World-space grid, so camera motion is visible even in an empty world."""
        width, height = self.screen.get_size()
        left = camera.x - camera.view_width / 2
        top = camera.y - camera.view_height / 2
        gx = math.floor(left / GRID_SIZE) * GRID_SIZE
        while gx <= left + width:
            sx = round(gx - left)
            pygame.draw.line(self.screen, GRID, (sx, 0), (sx, height))
            gx += GRID_SIZE
        gy = math.floor(top / GRID_SIZE) * GRID_SIZE
        while gy <= top + height:
            sy = round(gy - top)
            pygame.draw.line(self.screen, GRID, (0, sy), (width, sy))
            gy += GRID_SIZE

    def _draw_player(self, camera: Camera, player: Player) -> None:
        if player.is_invulnerable and int(player.invulnerable_timer * 12) % 2:
            return  # blink while invulnerable
        if player.dead:
            color = PLAYER_DEAD
        elif player.is_dashing:
            color = PLAYER_DASH
        elif player.crouched:
            color = PLAYER_LOW
        else:
            color = PLAYER
        body = self._to_screen(camera, player.rect)
        pygame.draw.rect(self.screen, color, body)
        eye = pygame.Rect(0, 0, 6, 6)
        eye.top = body.top + 5
        if player.facing > 0:
            eye.right = body.right - 4
        else:
            eye.left = body.left + 4
        pygame.draw.rect(self.screen, EYE, eye)

    # -------------------------------------------------------------------- HUD

    def _label(self, text: str, color=TEXT, font: pygame.font.Font | None = None) -> pygame.Surface:
        """Text with a 1 px dark drop shadow, readable over any background."""
        font = font or self.font
        fg = font.render(text, True, color)
        surface = pygame.Surface((fg.get_width() + 1, fg.get_height() + 1), pygame.SRCALPHA)
        surface.blit(font.render(text, True, TEXT_SHADOW), (1, 1))
        surface.blit(fg, (0, 0))
        return surface

    def _draw_hud(self, player: Player, bench_enabled: bool, fps: float) -> None:
        width, height = self.screen.get_size()

        for i in range(player.config.max_health):
            color = HAZARD if i < player.health else HEALTH_EMPTY
            pygame.draw.rect(self.screen, color, (16 + i * 22, 14, 18, 18))

        y = 42
        for number, ability in enumerate(Ability, start=1):
            enabled = player.has(ability)
            label = f"[{number}] {ability.value}: {'ON' if enabled else 'OFF'}"
            self.screen.blit(self._label(label, ON if enabled else OFF), (16, y))
            y += 20
        bench = f"[B] Test bench: {'ON' if bench_enabled else 'OFF'}"
        self.screen.blit(self._label(bench, TEXT_DIM), (16, y))
        y += 24

        state = (
            f"vel {player.vx:+5.0f},{player.vy:+5.0f}   "
            f"ground {'yes' if player.on_ground else 'no'}   wall {player.wall_dir:+d}   "
            f"air jumps {player.air_jumps_left}   dash {'ready' if player.dash_available else 'used'}"
        )
        self.screen.blit(self._label(state, TEXT_DIM), (16, y))

        fps_label = self._label(f"{fps:4.0f} FPS", TEXT_DIM)
        self.screen.blit(fps_label, fps_label.get_rect(topright=(width - 16, 14)))

        for i, line in enumerate(CONTROLS_HINT):
            self.screen.blit(self._label(line, TEXT_DIM), (16, height - 46 + i * 20))

        if player.dead:
            message = self._label("DOWN - respawning...", TEXT, self.big_font)
            self.screen.blit(message, message.get_rect(center=(width // 2, height // 3)))
