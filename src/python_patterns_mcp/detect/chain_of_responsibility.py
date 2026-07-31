"""Detect Chain of Responsibility implementations.

Signals:

* class has a ``_next`` (or ``_successor``, ``next_handler``) attribute
  typed as itself (or an abstract base of itself)
* class has a ``set_next``/``set_successor`` method that assigns to that
  attribute
* class has a ``handle`` (or ``process``) method whose body forwards to
  ``self._next.handle(...)`` when appropriate
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_NEXT_NAMES = {
    "_next",
    "_successor",
    "_next_handler",
    "next_handler",
    "successor",
    "next",
}
_HANDLE_NAMES = {"handle", "process", "dispatch"}


class ChainOfResponsibilityDetector(PatternDetector):
    pattern = Pattern.CHAIN_OF_RESPONSIBILITY

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        hits: list[DetectedPattern] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            signals = self._analyse(node)
            if not signals:
                continue
            confidence = min(0.95, 0.4 + 0.15 * len(signals))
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

        next_attr = _find_next_attribute(cls)
        if next_attr is None:
            return []
        signals.append(f"stores next handler as {next_attr!r}")

        # set_next-style setter.
        setter = _find_setter(cls, next_attr)
        if setter:
            signals.append(f"setter method {setter!r} assigns to {next_attr!r}")

        # handle-style method forwards to self._next.<handle>().
        forwarders = _forwarding_methods(cls, next_attr)
        if not forwarders:
            return []  # not a chain — just an optional pointer.
        signals.append(
            f"{len(forwarders)} method(s) forward to next handler: "
            + ", ".join(sorted(forwarders))
        )
        return signals


def _find_next_attribute(cls: ast.ClassDef) -> str | None:
    init = _find_method(cls, "__init__")
    if init is None:
        return None
    for stmt in ast.walk(init):
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if not (isinstance(target, ast.Attribute)
                        and isinstance(target.value, ast.Name)
                        and target.value.id == "self"):
                    continue
                if target.attr in _NEXT_NAMES:
                    return target.attr
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Attribute):
            t = stmt.target
            if (
                isinstance(t.value, ast.Name)
                and t.value.id == "self"
                and t.attr in _NEXT_NAMES
            ):
                return t.attr
    return None


def _find_setter(cls: ast.ClassDef, next_attr: str) -> str | None:
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        for sub in ast.walk(stmt):
            if isinstance(sub, ast.Assign):
                for target in sub.targets:
                    if (
                        isinstance(target, ast.Attribute)
                        and target.attr == next_attr
                        and isinstance(target.value, ast.Name)
                        and target.value.id == "self"
                    ):
                        return stmt.name
    return None


def _forwarding_methods(cls: ast.ClassDef, next_attr: str) -> set[str]:
    """Return method names whose body invokes a handle-like method on
    ``self.<next_attr>``."""
    result: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and sub.func.attr in _HANDLE_NAMES | {stmt.name}
                and isinstance(sub.func.value, ast.Attribute)
                and sub.func.value.attr == next_attr
                and isinstance(sub.func.value.value, ast.Name)
                and sub.func.value.value.id == "self"
            ):
                result.add(stmt.name)
                break
    return result


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


__all__ = ["ChainOfResponsibilityDetector"]
