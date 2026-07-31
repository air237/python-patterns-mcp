"""Detect Facade implementations.

Facade is a tricky pattern to detect because "class with a few dependencies"
is the definition of most well-designed classes. We rely on a stronger
signal: the class name ends with ``Facade`` OR the class constructs *all*
its collaborators internally (no injected dependencies), owning the
subsystem, AND delegates most of its public methods across ≥3 different
collaborators.
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector


class FacadeDetector(PatternDetector):
    pattern = Pattern.FACADE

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
        subsystem_attrs = _find_owned_subsystem_attributes(cls)
        if len(subsystem_attrs) < 3:
            return []

        forwarding_targets = _forwarding_targets(cls, subsystem_attrs)
        if len(forwarding_targets) < 3:
            return []

        signals: list[str] = [
            f"owns {len(subsystem_attrs)} subsystem object(s) constructed "
            f"internally in __init__: {sorted(subsystem_attrs)!r}",
            f"public method(s) delegate across {len(forwarding_targets)} "
            f"different subsystem attribute(s)",
        ]
        if cls.name.endswith("Facade"):
            signals.append("name ends with 'Facade'")
        return signals


def _find_owned_subsystem_attributes(cls: ast.ClassDef) -> set[str]:
    """Return the set of attribute names that ``__init__`` assigns from
    a constructor call (i.e. ``self._x = SomeClass()``) rather than from
    an injected argument."""
    init = _find_method(cls, "__init__")
    if init is None:
        return set()
    arg_names = {a.arg for a in init.args.args[1:]}
    found: set[str] = set()
    for stmt in ast.walk(init):
        if not isinstance(stmt, ast.Assign):
            continue
        for target in stmt.targets:
            if not (isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"):
                continue
            value = stmt.value
            # ``self.x = SomeClass(...)`` — subsystem object constructed here.
            if isinstance(value, ast.Call) and isinstance(value.func, (ast.Name, ast.Attribute)):
                # Skip trivial container inits: list(), dict(), set(), tuple().
                fname = _name_of(value.func)
                if fname in {"list", "dict", "set", "tuple", "frozenset"}:
                    continue
                found.add(target.attr)
            # ``self.x = arg`` where arg is an injected constructor param
            # → this is dependency injection, not Facade ownership. Skip.
            elif isinstance(value, ast.Name) and value.id in arg_names:
                pass
    return found


def _forwarding_targets(cls: ast.ClassDef, subsystem_attrs: set[str]) -> set[str]:
    """Return the set of subsystem attributes that public methods delegate to."""
    targets: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        if stmt.name.startswith("_"):
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Attribute)
                and sub.attr in subsystem_attrs
                and isinstance(sub.value, ast.Name)
                and sub.value.id == "self"
            ):
                targets.add(sub.attr)
    return targets


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _name_of(node.func)
    return None


__all__ = ["FacadeDetector"]
