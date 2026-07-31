"""Adapter — make a class with the wrong shape look right to the client.

Classic refactoring.guru example: a ``RoundHole`` only accepts ``RoundPeg``s,
but we have a ``SquarePeg`` we want to push through. The adapter wraps the
square peg and exposes the round-peg interface.

In Python, duck typing often removes the need for an explicit adapter — if
``SquarePeg`` already had a ``radius`` property, ``RoundHole.fits`` would
just work. The example below assumes the two APIs are genuinely incompatible.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


# ── Existing, incompatible code we don't want to change ──────────────────


@dataclass(frozen=True)
class RoundPeg:
    radius: float


class RoundHole:
    def __init__(self, radius: float) -> None:
        self._radius = radius

    def fits(self, peg: RoundPeg) -> bool:
        return peg.radius <= self._radius


@dataclass(frozen=True)
class SquarePeg:
    width: float


# ── The adapter ──────────────────────────────────────────────────────────


class SquarePegAdapter(RoundPeg):
    """Treat a ``SquarePeg`` as a ``RoundPeg``.

    Equivalent radius = the radius of the smallest circle that contains the
    square — half the diagonal.
    """

    def __init__(self, peg: SquarePeg) -> None:
        super().__init__(radius=peg.width * math.sqrt(2) / 2)
        self._adapted = peg
