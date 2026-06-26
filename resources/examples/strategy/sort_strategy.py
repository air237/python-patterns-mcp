"""Strategy — interchangeable algorithms behind a stable interface.

In Python, the Strategy pattern is most often just a *callable parameter*:
since functions are first-class, you pass ``sorted(xs, key=fn)`` instead of
hand-rolling a Comparator hierarchy.

A class-based Strategy is still useful when the strategy carries state, must
be configured at construction, or you want the protocol to be enforced
by ABCs / Protocols at type-check time.

Both styles are shown below.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable, Sequence


# ── Class-based Strategy ─────────────────────────────────────────────────


class SortStrategy(ABC):
    """The strategy interface."""

    @abstractmethod
    def sort(self, data: Sequence[int]) -> list[int]: ...


class QuickSortStrategy(SortStrategy):
    def sort(self, data: Sequence[int]) -> list[int]:
        # Python's sorted() is Timsort, not quicksort. The name reflects intent.
        return sorted(data)


class ReverseSortStrategy(SortStrategy):
    def sort(self, data: Sequence[int]) -> list[int]:
        return sorted(data, reverse=True)


class SortContext:
    """The context that uses the strategy."""

    def __init__(self, strategy: SortStrategy) -> None:
        self._strategy = strategy

    def set_strategy(self, strategy: SortStrategy) -> None:
        self._strategy = strategy

    def execute(self, data: Sequence[int]) -> list[int]:
        return self._strategy.sort(data)


# ── Pythonic Strategy: just a callable ───────────────────────────────────


def sort_with(data: Sequence[int], strategy: Callable[[Sequence[int]], list[int]]) -> list[int]:
    """The same idea with no classes — ``strategy`` is any callable."""
    return strategy(data)


# Pre-built strategies as ordinary functions:
ascending: Callable[[Sequence[int]], list[int]] = sorted
descending: Callable[[Sequence[int]], list[int]] = lambda xs: sorted(xs, reverse=True)
