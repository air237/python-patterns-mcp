"""Detect Prototype implementations.

Signals:

* class defines a ``clone`` method (with or without an argument)
* the ``clone`` method's body returns a call to ``copy.deepcopy`` /
  ``copy.copy`` / ``self.__class__(...)`` — an actual cloning call, not
  just any function named ``clone``
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector


class PrototypeDetector(PatternDetector):
    pattern = Pattern.PROTOTYPE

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
        clone_fn = _find_method(cls, "clone")
        if clone_fn is None:
            return []

        signals = ["has clone() method"]

        strategy = _clone_strategy(clone_fn)
        if strategy is None:
            # A method literally called "clone" that doesn't clone is
            # false positive territory — skip.
            return []
        signals.append(f"clone() delegates to {strategy}")
        return signals


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


def _clone_strategy(fn: ast.FunctionDef) -> str | None:
    """Return a description of *how* clone() clones, or None if we can't
    tell it actually clones."""
    for sub in ast.walk(fn):
        if isinstance(sub, ast.Call):
            # copy.deepcopy(...) / copy.copy(...)
            if isinstance(sub.func, ast.Attribute):
                if sub.func.attr in {"deepcopy", "copy"} and isinstance(sub.func.value, ast.Name):
                    if sub.func.value.id == "copy":
                        return f"copy.{sub.func.attr}"
            # __class__(...) — direct construction
            if isinstance(sub.func, ast.Attribute) and sub.func.attr == "__class__":
                return "self.__class__(...)"
            # Bare deepcopy / copy import
            if isinstance(sub.func, ast.Name) and sub.func.id in {"deepcopy", "copy"}:
                return sub.func.id
    return None


__all__ = ["PrototypeDetector"]
