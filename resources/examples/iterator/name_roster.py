"""Iterator — traverse a collection without exposing its representation.

The Iterator pattern is *native* in Python: the iterator protocol is just
two dunder methods (``__iter__`` and ``__next__``), and generator functions
collapse it to a single ``yield``.

Both flavours are shown:

* :class:`NameRoster` — a custom container with an explicit iterator class
  (the formal GoF recipe).
* :func:`reversed_names` — a generator function that does the same job in
  three lines.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator


@dataclass
class NameRoster:
    """Aggregate / Collection — holds the data and produces iterators."""

    names: list[str] = field(default_factory=list)

    def add(self, name: str) -> None:
        self.names.append(name)

    def __iter__(self) -> Iterator[str]:
        return _NameIterator(self.names)


class _NameIterator:
    """Custom iterator — separate from the collection so multiple iterators
    can run over the same collection concurrently."""

    def __init__(self, names: list[str]) -> None:
        self._names = names
        self._index = 0

    def __iter__(self) -> "_NameIterator":
        return self

    def __next__(self) -> str:
        if self._index >= len(self._names):
            raise StopIteration
        value = self._names[self._index]
        self._index += 1
        return value


# ── Generator-based alternative ──────────────────────────────────────────


def reversed_names(roster: NameRoster) -> Iterator[str]:
    """The same idea as a generator function — three lines, identical contract."""
    for i in range(len(roster.names) - 1, -1, -1):
        yield roster.names[i]
