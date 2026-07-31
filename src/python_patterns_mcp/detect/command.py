"""Detect Command implementations.

Signals:

* class has an ``execute()`` method (with or without ``undo()``)
* class name ends with ``Command`` (or is a concrete subclass of a class
  named ``*Command``)
* has at least one concrete subclass (or is itself a concrete command)

The detector flags the abstract Command base class (or concrete commands
if there's no explicit base). Confidence rises when the class is part of
an inheritance hierarchy and when ``undo`` is also present.
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector


class CommandDetector(PatternDetector):
    pattern = Pattern.COMMAND

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        # 1) Find abstract Command bases (name ends "Command", has abstract execute).
        abstract_commands: dict[str, ast.ClassDef] = {}
        for cls in classes:
            if not cls.name.endswith("Command"):
                continue
            execute = _find_method(cls, "execute")
            if execute is None:
                continue
            if _is_abstract(execute) or _has_abstract_method(cls):
                abstract_commands[cls.name] = cls

        hits: list[DetectedPattern] = []

        # 2) If any abstract Command base exists, emit a hit for it, boosted
        # by concrete-command count + undo presence.
        for name, cls in abstract_commands.items():
            concretes = [
                c for c in classes
                if c is not cls
                and any(_name_of(b) == name for b in c.bases)
            ]
            if not concretes:
                continue

            has_undo = any(_find_method(c, "undo") for c in concretes)
            signals = [
                f"{len(concretes)} concrete command subclass(es) inheriting {name!r}",
                "abstract execute() method",
            ]
            if has_undo:
                signals.append("concrete commands provide undo()")

            confidence = 0.5 + 0.1 * min(len(concretes), 3)
            if has_undo:
                confidence += 0.1
            confidence = max(0.1, min(0.95, confidence))

            hits.append(
                DetectedPattern(
                    pattern=self.pattern,
                    location=cls.name,
                    file=origin,
                    line=cls.lineno,
                    confidence=confidence,
                    signals=signals,
                )
            )
        return hits


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


def _is_abstract(fn: ast.FunctionDef) -> bool:
    for deco in fn.decorator_list:
        n = _name_of(deco)
        if n == "abstractmethod":
            return True
    return False


def _has_abstract_method(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and _is_abstract(stmt):
            return True
    return False


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _name_of(node.func)
    return None


__all__ = ["CommandDetector"]
