"""Detect Factory Method implementations.

Signals (each adds confidence):

* class contains one or more ``@abstractmethod``-decorated methods whose
  name matches ``create_*`` / ``make_*`` / ``build_*`` / ``factory``
* the class has at least one concrete subclass in the same module that
  overrides the factory method
* the class inherits from ``ABC`` / ``ABCMeta``

The detector flags the abstract *Creator*, not the concrete creators — that
is the pattern's participant of interest.
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_FACTORY_PREFIXES = ("create_", "make_", "build_")
_FACTORY_EXACT = {"factory", "create", "make", "build"}


class FactoryMethodDetector(PatternDetector):
    pattern = Pattern.FACTORY_METHOD

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        # First pass: find abstract creators with factory-method-shaped abstract methods.
        creators: dict[str, tuple[ast.ClassDef, set[str]]] = {}
        for cls in classes:
            factory_methods = _abstract_factory_methods(cls)
            if not factory_methods:
                continue
            # Must look like an abstract creator: inherits ABC, or has any
            # abstract method (already established).
            creators[cls.name] = (cls, factory_methods)

        if not creators:
            return []

        # Second pass: count concrete subclasses that actually override
        # the factory method(s).
        concrete_counts: dict[str, int] = dict.fromkeys(creators, 0)
        for cls in classes:
            if cls.name in creators:
                continue
            for base in cls.bases:
                base_name = _name_of(base)
                if base_name in creators:
                    _creator_cls, factory_methods = creators[base_name]
                    concrete_method_names = {
                        m.name for m in cls.body if isinstance(m, ast.FunctionDef)
                    }
                    if factory_methods & concrete_method_names:
                        concrete_counts[base_name] += 1

        hits: list[DetectedPattern] = []
        for name, (cls, factory_methods) in creators.items():
            concrete = concrete_counts[name]
            signals = [
                f"abstract factory method(s): {', '.join(sorted(factory_methods))}",
            ]
            if _inherits_abc(cls):
                signals.append("inherits from ABC")
            signals.append(f"{concrete} concrete creator subclass(es) in same source")

            # Base confidence: 0.5. +0.1 per concrete override (up to +0.3).
            # +0.1 for ABC inheritance. Penalise if no concrete creator found
            # (could just be a plain abstract class).
            confidence = 0.5 + 0.1 * min(concrete, 3)
            if _inherits_abc(cls):
                confidence += 0.1
            if concrete == 0:
                confidence -= 0.2  # weak: could be Template Method or plain ABC
            confidence = max(0.1, min(0.95, confidence))

            # Only emit if there's at least one concrete override — otherwise
            # we're likely misidentifying a plain ABC.
            if concrete >= 1:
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


def _abstract_factory_methods(cls: ast.ClassDef) -> set[str]:
    """Return the names of ``@abstractmethod`` methods that look like factory methods."""
    methods: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if not _is_abstract(stmt):
            continue
        if _looks_like_factory(stmt.name):
            methods.add(stmt.name)
    return methods


def _is_abstract(fn: ast.FunctionDef) -> bool:
    for deco in fn.decorator_list:
        name = _name_of(deco)
        if name == "abstractmethod":
            return True
    return False


def _looks_like_factory(name: str) -> bool:
    if name in _FACTORY_EXACT:
        return True
    return any(name.startswith(p) for p in _FACTORY_PREFIXES)


def _inherits_abc(cls: ast.ClassDef) -> bool:
    for base in cls.bases:
        n = _name_of(base)
        if n in {"ABC", "ABCMeta"}:
            return True
    for kw in cls.keywords:
        if kw.arg == "metaclass" and _name_of(kw.value) == "ABCMeta":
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


__all__ = ["FactoryMethodDetector"]
