"""Detect Interpreter implementations.

Signals for the abstract Expression base class:

* class has an ``@abstractmethod`` named ``interpret`` (or ``eval``,
  ``evaluate``, ``execute``)
* has ≥2 concrete subclasses in the same source, each overriding that
  interpret method
* at least one non-terminal subclass whose interpret body **recurses**
  into ``self.<field>.interpret(...)`` — Interpreter's defining move.
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_INTERPRET_NAMES = {"interpret", "eval", "evaluate", "execute", "reduce"}


class InterpreterDetector(PatternDetector):
    pattern = Pattern.INTERPRETER

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        # Find abstract Expression bases.
        candidates: dict[str, tuple[ast.ClassDef, str]] = {}
        for cls in classes:
            interpret_name = _abstract_interpret_name(cls)
            if interpret_name is None:
                continue
            candidates[cls.name] = (cls, interpret_name)

        if not candidates:
            return []

        hits: list[DetectedPattern] = []
        for name, (cls, interpret_name) in candidates.items():
            concretes = [
                c for c in classes
                if c is not cls
                and any(_name_of(b) == name for b in c.bases)
                and _has_method(c, interpret_name)
            ]
            if len(concretes) < 2:
                continue

            # Is at least one concrete recursion-shaped?
            recursion = _count_recursive_interpret(concretes, interpret_name)
            if recursion == 0:
                # Without recursion, Interpreter degenerates to Strategy.
                continue

            signals = [
                f"abstract {interpret_name!r} method",
                f"{len(concretes)} concrete grammar rule(s) inheriting {name!r}",
                f"{recursion} non-terminal rule(s) recurse into "
                f"child.{interpret_name}(...)",
            ]

            confidence = 0.5 + 0.1 * min(len(concretes), 4)
            confidence += 0.05 * min(recursion, 2)
            confidence = min(0.95, confidence)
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


def _abstract_interpret_name(cls: ast.ClassDef) -> str | None:
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name not in _INTERPRET_NAMES:
            continue
        for deco in stmt.decorator_list:
            if _name_of(deco) == "abstractmethod":
                return stmt.name
    return None


def _has_method(cls: ast.ClassDef, name: str) -> bool:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return True
    return False


def _count_recursive_interpret(concretes: list[ast.ClassDef], interpret_name: str) -> int:
    count = 0
    for cls in concretes:
        for stmt in cls.body:
            if not isinstance(stmt, ast.FunctionDef) or stmt.name != interpret_name:
                continue
            for sub in ast.walk(stmt):
                if (
                    isinstance(sub, ast.Call)
                    and isinstance(sub.func, ast.Attribute)
                    and sub.func.attr == interpret_name
                ):
                    # Not the call at the very top of the method — but any
                    # nested call from a child field.
                    if isinstance(sub.func.value, ast.Attribute):
                        # self.<field>.interpret(...)
                        v = sub.func.value
                        if isinstance(v.value, ast.Name) and v.value.id == "self":
                            count += 1
                            break
    return count


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _name_of(node.func)
    if isinstance(node, ast.Subscript):
        return _name_of(node.value)
    return None


__all__ = ["InterpreterDetector"]
