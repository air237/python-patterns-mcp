"""Template Method — an algorithm skeleton with hook steps.

The abstract class defines the algorithm in a single ``template`` method
that calls a fixed sequence of steps. Subclasses override some of the
steps (the ``hooks``) but never the template itself — that would defeat
the whole point of the pattern (invariant order of steps).

In Python, the "sealed template" concept is a *convention*, not enforced.
Rely on documentation and (optionally) ``typing.final`` to communicate
intent. Refactoring ``template-method-mark-final`` can add the decorator
for you.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class DataProcessor(ABC):
    """The abstract class. Its ``run()`` method is the template — it
    calls the three hook methods in the order every subclass must respect."""

    def run(self, source: str) -> str:
        """The template method — do not override in subclasses."""
        raw = self.load(source)
        cleaned = self.clean(raw)
        return self.render(cleaned)

    @abstractmethod
    def load(self, source: str) -> str: ...

    def clean(self, raw: str) -> str:
        """A hook with a sensible default. Subclasses may override."""
        return raw.strip()

    @abstractmethod
    def render(self, cleaned: str) -> str: ...


class CsvProcessor(DataProcessor):
    def load(self, source: str) -> str:
        return f"CSV-loaded({source})"

    def render(self, cleaned: str) -> str:
        return f"CSV: {cleaned}"


class JsonProcessor(DataProcessor):
    def load(self, source: str) -> str:
        return f"JSON-loaded({source})"

    def clean(self, raw: str) -> str:
        # Override the default hook — JSON needs whitespace preserved.
        return raw

    def render(self, cleaned: str) -> str:
        return f"JSON: {cleaned}"
