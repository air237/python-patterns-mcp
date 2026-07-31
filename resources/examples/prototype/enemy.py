"""Prototype — clone an existing object instead of building a new one from scratch.

Useful when object construction is expensive (deep configuration, remote
lookup) or when you want to snapshot the *current* state of an object.

Python has a built-in Prototype in :mod:`copy` — ``copy.deepcopy(obj)``.
The pattern is essentially always ``copy.deepcopy``. The class-based
recipe below matters when you want:

* the prototype to control how it's cloned (e.g. reset some fields),
* an explicit ``clone()`` in the API for readability.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field


@dataclass
class Prototype:
    """Base class that plugs Python's :func:`copy.deepcopy` into a
    named ``clone()`` method."""

    def clone(self) -> "Prototype":
        return copy.deepcopy(self)


@dataclass
class Enemy(Prototype):
    """A concrete prototype — supply defaults, clone the whole graph."""

    name: str
    hp: int
    weapons: list[str] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=dict)


# ── Usage — clone to spawn each new enemy from a canonical template ──
#
#     goblin = Enemy(name="Goblin", hp=30, weapons=["dagger"], stats={"str": 8})
#     army = [goblin.clone() for _ in range(10)]
#     army[0].hp = 1  # ← mutating one clone does NOT touch the template
