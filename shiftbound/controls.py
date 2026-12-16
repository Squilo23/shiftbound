"""Device-independent input for one simulation step."""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Controls:
    """What the player is doing this step.

    `move_x`/`move_y` are -1, 0 or +1 (held directions; `move_y` only aims the
    dash, +1 is down). `*_pressed` flags are one-shot events: true only for the
    single step that consumes them. `jump_held` drives variable jump height.
    """

    move_x: int = 0
    move_y: int = 0
    jump_held: bool = False
    jump_pressed: bool = False
    dash_pressed: bool = False
    slide_pressed: bool = False

    def held_only(self) -> Controls:
        """The same held input with every one-shot press cleared."""
        return replace(self, jump_pressed=False, dash_pressed=False, slide_pressed=False)

    def with_presses_from(self, other: Controls) -> Controls:
        """This input with `other`'s still-unconsumed presses added."""
        return replace(
            self,
            jump_pressed=self.jump_pressed or other.jump_pressed,
            dash_pressed=self.dash_pressed or other.dash_pressed,
            slide_pressed=self.slide_pressed or other.slide_pressed,
        )
