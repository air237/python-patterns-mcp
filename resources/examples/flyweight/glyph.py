"""Flyweight — share fine-grained objects to save memory.

Split state into:

* **intrinsic** state — shared, context-free, immutable (e.g. glyph shape,
  tile texture);
* **extrinsic** state — context-dependent, passed in at call time (e.g.
  position, colour).

The Flyweight factory hands out cached instances keyed by intrinsic state,
so ten thousand glyphs that share the same character share exactly one
object.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Glyph:
    """A flyweight — intrinsic state only (the character shape).

    Because it's a frozen dataclass with ``slots``, instances are hashable
    and cheap to keep around forever.
    """

    character: str
    font: str

    def render(self, x: int, y: int, colour: str) -> str:
        """Extrinsic state (position + colour) comes in at call time."""
        return f"{self.character!r}@{self.font}[{x},{y}]({colour})"


class GlyphFactory:
    """The flyweight factory — hands out cached instances."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, str], Glyph] = {}

    def get(self, character: str, font: str) -> Glyph:
        key = (character, font)
        if key not in self._cache:
            self._cache[key] = Glyph(character=character, font=font)
        return self._cache[key]

    def cache_size(self) -> int:
        return len(self._cache)


# ── Usage sketch ─────────────────────────────────────────────────────
#
#     factory = GlyphFactory()
#     doc = "Hello, hello!"
#     # 12 characters, but only 8 unique glyphs → 8 objects in the cache.
#     for i, ch in enumerate(doc):
#         glyph = factory.get(ch, font="Sans")
#         glyph.render(x=i * 10, y=0, colour="black")
