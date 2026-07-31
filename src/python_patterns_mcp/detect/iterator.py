"""Detect Iterator implementations.

Two flavours:

* **Classic explicit iterator** — a dedicated iterator class with both
  ``__iter__`` and ``__next__``, kept separate from the collection so
  multiple traversals can run concurrently.
* **Aggregate that returns iterators** — the collection class implements
  ``__iter__`` returning a new iterator object (typical Python idiom).

The detector flags the *iterator* class (or the aggregate whose
``__iter__`` returns a custom iterator, not a built-in). Generator
functions (``def foo(): yield x``) are the Pythonic Iterator equivalent
but we deliberately don't flag them — the pattern isn't visible in class
form and false positives would swamp real hits.
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector


class IteratorDetector(PatternDetector):
    pattern = Pattern.ITERATOR

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        hits: list[DetectedPattern] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            signals = self._analyse(node)
            if not signals:
                continue
            confidence = min(0.95, 0.5 + 0.15 * len(signals))
            hits.append(
                DetectedPattern(
                    pattern=self.pattern,
                    location=node.name,
                    file=origin,
                    line=node.lineno,
                    confidence=confidence,
                    signals=signals,
                )
            )
        return hits

    def _analyse(self, cls: ast.ClassDef) -> list[str]:
        has_iter = any(
            isinstance(m, ast.FunctionDef) and m.name == "__iter__"
            for m in cls.body
        )
        has_next = any(
            isinstance(m, ast.FunctionDef) and m.name == "__next__"
            for m in cls.body
        )

        # Classic explicit iterator: both __iter__ and __next__.
        if has_iter and has_next:
            return [
                "implements both __iter__ and __next__ (explicit iterator class)",
            ]

        # Aggregate that returns a custom iterator class.
        if has_iter:
            iter_fn = _find_method(cls, "__iter__")
            if iter_fn is not None and _returns_custom_iterator(iter_fn):
                return [
                    "__iter__ returns a custom iterator class "
                    "(aggregate that hands out iterators)",
                ]
        return []


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


def _returns_custom_iterator(fn: ast.FunctionDef) -> bool:
    """Return True iff the body has ``return SomeClass(...)`` for a name
    that ISN'T a built-in iterator factory (list/tuple/dict etc.)."""
    builtins = {"iter", "list", "tuple", "dict", "set", "frozenset", "reversed", "enumerate"}
    for sub in ast.walk(fn):
        if not isinstance(sub, ast.Return):
            continue
        if isinstance(sub.value, ast.Call):
            callee = sub.value.func
            if isinstance(callee, ast.Name) and callee.id not in builtins:
                return True
            if isinstance(callee, ast.Attribute) and callee.attr not in builtins:
                return True
    return False


__all__ = ["IteratorDetector"]
