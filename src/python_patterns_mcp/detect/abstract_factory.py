"""Detect Abstract Factory implementations.

An Abstract Factory has *two or more* abstract factory methods on the
same class. That's the key structural difference from Factory Method,
which has exactly one abstract factory method.

Signals:

* class has ≥ 2 abstract methods whose names match ``create_*`` /
  ``make_*`` / ``build_*``
* class inherits from ``ABC``
* has at least one concrete subclass overriding all abstract factory methods
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_FACTORY_PREFIXES = ("create_", "make_", "build_")


class AbstractFactoryDetector(PatternDetector):
    pattern = Pattern.ABSTRACT_FACTORY

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        abstract_factories: dict[str, tuple[ast.ClassDef, set[str]]] = {}
        for cls in classes:
            factory_methods = _abstract_factory_methods(cls)
            if len(factory_methods) < 2:
                continue  # <-- Factory Method (1 method), not Abstract Factory
            abstract_factories[cls.name] = (cls, factory_methods)

        if not abstract_factories:
            return []

        # Concrete subclasses that override ALL factory methods.
        concrete_counts: dict[str, int] = dict.fromkeys(abstract_factories, 0)
        for cls in classes:
            for base in cls.bases:
                base_name = _name_of(base)
                if base_name not in abstract_factories:
                    continue
                _base_cls, factory_methods = abstract_factories[base_name]
                sub_methods = {
                    m.name for m in cls.body if isinstance(m, ast.FunctionDef)
                }
                if factory_methods.issubset(sub_methods):
                    concrete_counts[base_name] += 1

        hits: list[DetectedPattern] = []
        for name, (cls, factory_methods) in abstract_factories.items():
            concrete = concrete_counts[name]
            signals = [
                f"{len(factory_methods)} abstract factory methods: "
                + ", ".join(sorted(factory_methods)),
                f"{concrete} concrete factory subclass(es) override all factory methods",
            ]
            if _inherits_abc(cls):
                signals.append("inherits from ABC")

            confidence = 0.5 + 0.1 * min(concrete, 3)
            if _inherits_abc(cls):
                confidence += 0.1
            if concrete == 0:
                confidence -= 0.2
            confidence = max(0.1, min(0.95, confidence))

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
    methods: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if not _is_abstract(stmt):
            continue
        if any(stmt.name.startswith(p) for p in _FACTORY_PREFIXES):
            methods.add(stmt.name)
    return methods


def _is_abstract(fn: ast.FunctionDef) -> bool:
    for deco in fn.decorator_list:
        if _name_of(deco) == "abstractmethod":
            return True
    return False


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


__all__ = ["AbstractFactoryDetector"]
