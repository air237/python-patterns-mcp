"""Detect Adapter implementations.

Two flavours are recognised:

* **Object adapter**: class holds the adaptee as an attribute (``self._adaptee``,
  ``self._legacy``, etc.) and delegates at least one method to it.
* **Class adapter**: class inherits from the target interface AND the adaptee,
  translating in the overridden method(s).

Signals (each adds confidence):

* class name ends with ``Adapter``
* stores an adaptee attribute (object adapter)
* has multiple bases and inherits from *both* an abstract-looking and a
  concrete class (class adapter)
* at least one method delegates to the adaptee attribute
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_ADAPTEE_NAMES = {
    "_adaptee",
    "_adapted",
    "_legacy",
    "_target",
    "_wrapped",
    "adaptee",
    "adapted",
    "legacy",
}


class AdapterDetector(PatternDetector):
    pattern = Pattern.ADAPTER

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

        adaptee_attr = _find_adaptee_attribute(cls)
        if adaptee_attr is not None:
            signals.append(f"stores adaptee as {adaptee_attr!r} in __init__")
            forwarding = _forwarding_methods(cls, adaptee_attr)
            if forwarding:
                signals.append(
                    f"{len(forwarding)} method(s) delegate to {adaptee_attr!r}: "
                    + ", ".join(sorted(forwarding))
                )
        elif not _has_class_adapter_shape(cls):
            return []  # not an adapter

        if cls.name.endswith("Adapter"):
            signals.append("name ends with 'Adapter'")

        if _has_class_adapter_shape(cls) and adaptee_attr is None:
            signals.append(
                "multiple-inheritance shape (target + adaptee bases) — "
                "class adapter"
            )

        # Must have either delegation or class-adapter shape *and* an
        # Adapter-ish signal — otherwise it's just composition.
        strong = any("Adapter" in s or "delegate" in s or "adaptee" in s for s in signals)
        return signals if strong else []


def _find_adaptee_attribute(cls: ast.ClassDef) -> str | None:
    init = _find_method(cls, "__init__")
    if init is None:
        return None
    arg_names = {a.arg for a in init.args.args[1:]}
    for stmt in ast.walk(init):
        if not isinstance(stmt, ast.Assign):
            continue
        for target in stmt.targets:
            if not (isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"):
                continue
            if isinstance(stmt.value, ast.Name) and stmt.value.id in arg_names:
                if target.attr in _ADAPTEE_NAMES:
                    return target.attr
    return None


def _forwarding_methods(cls: ast.ClassDef, adaptee_attr: str) -> set[str]:
    result: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Attribute)
                and sub.attr == adaptee_attr
                and isinstance(sub.value, ast.Name)
                and sub.value.id == "self"
            ):
                result.add(stmt.name)
                break
    return result


def _has_class_adapter_shape(cls: ast.ClassDef) -> bool:
    """Return True iff the class has ≥2 bases and the class name looks like
    an adapter (ends with ``Adapter``). The class-adapter idiom is rare and
    prone to false positives; require the name hint."""
    if len(cls.bases) < 2:
        return False
    if not cls.name.endswith("Adapter"):
        return False
    return True


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


__all__ = ["AdapterDetector"]
