"""Detect Builder implementations.

Signals:

* a class whose name ends with ``Builder``
* AND has a ``build`` (or ``build_<x>``) method that returns a value
* AND has at least one fluent-style method (returns ``self``)
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector


class BuilderDetector(PatternDetector):
    pattern = Pattern.BUILDER

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        hits: list[DetectedPattern] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            signals = self._analyse(node)
            if (
                "name ends with 'Builder'" not in signals
                and "build() method present" not in signals
            ):
                continue  # too weak — skip
            if not signals:
                continue
            confidence = min(0.95, 0.3 + 0.2 * len(signals))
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
        signals: list[str] = []

        if cls.name.endswith("Builder"):
            signals.append("name ends with 'Builder'")

        has_build = False
        fluent_count = 0
        for stmt in cls.body:
            if not isinstance(stmt, ast.FunctionDef):
                continue
            if stmt.name == "build" or stmt.name.startswith("build_"):
                has_build = True
            if _returns_self(stmt) and stmt.name != "__init__" and stmt.name != "build":
                fluent_count += 1

        if has_build:
            signals.append("build() method present")
        if fluent_count >= 1:
            signals.append(f"{fluent_count} fluent setter method(s) returning self")
        return signals


def _returns_self(fn: ast.FunctionDef) -> bool:
    for sub in ast.walk(fn):
        if (
            isinstance(sub, ast.Return)
            and isinstance(sub.value, ast.Name)
            and sub.value.id == "self"
        ):
            return True
    return False


__all__ = ["BuilderDetector"]
