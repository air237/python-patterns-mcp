"""Detect Decorator (GoF) implementations.

Signals:

* class has an ``__init__`` that takes a wrappee and stores it as a private
  attribute (``self._wrappee = wrappee``, ``self._component = ...`` etc.)
* class inherits from the same base as its wrappee attribute type (or has
  the same method name that delegates to the wrappee)
* class name ends with ``Decorator``
* at least one method on the class forwards to the wrappee attribute
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_WRAPPEE_NAMES = {
    "_wrappee",
    "_wrapped",
    "_component",
    "_delegate",
    "_inner",
    "_target",
}


class DecoratorDetector(PatternDetector):
    pattern = Pattern.DECORATOR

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

        wrappee_attr = _find_wrappee_attribute(cls)
        if wrappee_attr is None:
            return []

        signals.append(f"stores wrappee as {wrappee_attr!r} in __init__")

        # Method that forwards to the wrappee attribute.
        forwarding = _forwarding_methods(cls, wrappee_attr)
        if not forwarding:
            return []  # not a decorator — just composition
        signals.append(
            f"{len(forwarding)} method(s) delegate to {wrappee_attr!r}: "
            + ", ".join(sorted(forwarding))
        )

        if cls.name.endswith("Decorator"):
            signals.append("name ends with 'Decorator'")

        # Bonus: subclass of a base whose name also appears as the wrappee
        # type annotation (common decorator idiom).
        for base in cls.bases:
            base_name = _name_of(base)
            if base_name and _wrappee_type_matches(cls, base_name):
                signals.append(f"wrappee type matches base {base_name!r}")
                break

        return signals


def _find_wrappee_attribute(cls: ast.ClassDef) -> str | None:
    """Return the ``self._<attr>`` name that ``__init__`` stores a
    constructor argument into, if it matches a canonical wrappee name."""
    init = _find_method(cls, "__init__")
    if init is None:
        return None
    # Names of positional args (skip ``self``).
    arg_names = {a.arg for a in init.args.args[1:]}
    for stmt in ast.walk(init):
        if not isinstance(stmt, ast.Assign):
            continue
        for target in stmt.targets:
            if not (isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"):
                continue
            # Must be assigning an argument (or wrapping it).
            if isinstance(stmt.value, ast.Name) and stmt.value.id in arg_names:
                if target.attr in _WRAPPEE_NAMES:
                    return target.attr
    return None


def _forwarding_methods(cls: ast.ClassDef, wrappee_attr: str) -> set[str]:
    """Return the set of method names whose body references ``self.<wrappee_attr>``."""
    result: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Attribute)
                and isinstance(sub.value, ast.Attribute)
                and sub.value.attr == wrappee_attr
                and isinstance(sub.value.value, ast.Name)
                and sub.value.value.id == "self"
            ):
                result.add(stmt.name)
                break
            if (
                isinstance(sub, ast.Attribute)
                and sub.attr == wrappee_attr
                and isinstance(sub.value, ast.Name)
                and sub.value.id == "self"
            ):
                # e.g. ``self._wrappee.something()``
                result.add(stmt.name)
                break
    return result


def _wrappee_type_matches(cls: ast.ClassDef, base_name: str) -> bool:
    """Return True iff the ``__init__`` argument corresponding to the wrappee
    is annotated with the same type as ``base_name``."""
    init = _find_method(cls, "__init__")
    if init is None:
        return False
    for arg in init.args.args[1:]:
        if arg.annotation is None:
            continue
        ann = _name_of(arg.annotation)
        if ann == base_name:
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
    return None


__all__ = ["DecoratorDetector"]
