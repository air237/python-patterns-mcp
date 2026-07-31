"""Detect Mediator implementations.

Signals for the *Mediator* base class:

* class has ≥1 abstract method (typically ``notify``/``broadcast``/``send``)
* the source contains ≥2 "colleague" classes each holding a mediator
  reference (``self._mediator = ...``) and calling ``self._mediator.<method>(...)``

The detector flags the abstract mediator base. Confidence rises with the
number of colleagues that route through the mediator.
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_MEDIATOR_ATTRS = {
    "_mediator",
    "_router",
    "_hub",
    "_broker",
    "_coordinator",
}


class MediatorDetector(PatternDetector):
    pattern = Pattern.MEDIATOR

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        # Find abstract mediator bases (any class with abstract methods).
        mediator_bases: dict[str, ast.ClassDef] = {}
        for cls in classes:
            if _has_abstract_method(cls):
                mediator_bases[cls.name] = cls

        if not mediator_bases:
            return []

        # Colleagues: classes that store one of the mediator types as a
        # private ``_mediator`` (etc.) attribute and call through it.
        colleagues_by_mediator: dict[str, list[str]] = {n: [] for n in mediator_bases}
        for cls in classes:
            if _has_abstract_method(cls):
                continue
            mediator_attr, mediator_type = _find_mediator_attribute(cls)
            if mediator_attr is None or mediator_type is None:
                continue
            if mediator_type not in mediator_bases:
                continue
            if not _calls_mediator(cls, mediator_attr):
                continue
            colleagues_by_mediator[mediator_type].append(cls.name)

        hits: list[DetectedPattern] = []
        for name, cls in mediator_bases.items():
            colleagues = colleagues_by_mediator[name]
            if len(colleagues) < 2:
                continue
            signals = [
                f"{len(colleagues)} colleague class(es) call through the "
                f"mediator: {sorted(colleagues)!r}",
                "abstract mediator method(s) present",
            ]
            confidence = 0.5 + 0.1 * min(len(colleagues), 3)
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


def _has_abstract_method(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        for deco in stmt.decorator_list:
            if _name_of(deco) == "abstractmethod":
                return True
    return False


def _find_mediator_attribute(cls: ast.ClassDef) -> tuple[str | None, str | None]:
    init = _find_method(cls, "__init__")
    if init is None:
        return None, None
    arg_types: dict[str, str] = {}
    for arg in init.args.args[1:]:
        if arg.annotation is not None:
            t = _name_of(arg.annotation)
            if t is not None:
                arg_types[arg.arg] = t
    for stmt in ast.walk(init):
        if not isinstance(stmt, ast.Assign):
            continue
        for target in stmt.targets:
            if not (isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"):
                continue
            if target.attr not in _MEDIATOR_ATTRS:
                continue
            if isinstance(stmt.value, ast.Name) and stmt.value.id in arg_types:
                return target.attr, arg_types[stmt.value.id]
    return None, None


def _calls_mediator(cls: ast.ClassDef, mediator_attr: str) -> bool:
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and isinstance(sub.func.value, ast.Attribute)
                and sub.func.value.attr == mediator_attr
                and isinstance(sub.func.value.value, ast.Name)
                and sub.func.value.value.id == "self"
            ):
                return True
    return False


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
    if isinstance(node, ast.Subscript):
        return _name_of(node.value)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


__all__ = ["MediatorDetector"]
