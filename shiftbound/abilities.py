"""Traversal abilities the player can own independently of each other."""

from __future__ import annotations

from enum import Enum


class Ability(Enum):
    """Each value is the label shown in the debug HUD. Declaration order is the
    order of the debug toggle keys (1-4)."""

    DOUBLE_JUMP = "Double jump"
    WALL_JUMP = "Wall jump"
    AIR_DASH = "Air dash"
    SLIDE = "Slide"


ALL_ABILITIES: frozenset[Ability] = frozenset(Ability)
