"""Detect Strategy implementations.

A class is flagged as a Strategy if it:

* inherits from ``ABC`` (or has a base whose name ends with ``Strategy``),
* declares at least one ``@abstractmethod``,
* AND has at least two concrete subclasses in the same module overriding
  the abstract method.

The detector flags the abstract strategy class, not the concrete strategies.
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector


class StrategyDetector(PatternDetector):
    pattern = Pattern.STRATEGY

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.iter_child_nodes(tree) if isinstance(n, ast.ClassDef)]
        # also gather nested classes
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node not in classes:
                classes.append(node)

        # First pass: find abstract strategies.
        abstract_strategies: dict[str, tuple[ast.ClassDef, set[str]]] = {}
        for cls in classes:
            abstract_methods = _abstract_methods(cls)
            if not abstract_methods:
                continue
            if not (_inherits_abc(cls) or cls.name.endswith("Strategy") or _has_strategy_base(cls)):
                continue
            abstract_strategies[cls.name] = (cls, abstract_methods)

        # Second pass: count concrete subclasses per abstract strategy.
        concrete_counts: dict[str, int] = dict.fromkeys(abstract_strategies, 0)
        for cls in classes:
            for base in cls.bases:
                base_name = _name_of(base)
                if base_name in abstract_strategies and not _abstract_methods(cls):
                    concrete_counts[base_name] += 1

        hits: list[DetectedPattern] = []
        for name, (cls, abstract_methods) in abstract_strategies.items():
            concrete = concrete_counts[name]
            signals = [
                f"{len(abstract_methods)} abstract method(s): "
                + ", ".join(sorted(abstract_methods)),
            ]
            if _inherits_abc(cls):
                signals.append("inherits from ABC")
            if cls.name.endswith("Strategy"):
                signals.append("name ends with 'Strategy'")
            signals.append(f"{concrete} concrete subclass(es) in same source")

            confidence = 0.5 + 0.1 * concrete + (0.1 if cls.name.endswith("Strategy") else 0)
            if concrete < 2:
                # Too few concrete strategies — could be Factory Method, Template Method, etc.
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


def _abstract_methods(cls: ast.ClassDef) -> set[str]:
    methods: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        for deco in stmt.decorator_list:
            name = _name_of(deco)
            if name == "abstractmethod":
                methods.add(stmt.name)
                break
    return methods


def _inherits_abc(cls: ast.ClassDef) -> bool:
    for base in cls.bases:
        name = _name_of(base)
        if name in {"ABC", "ABCMeta"}:
            return True
    for kw in cls.keywords:
        if kw.arg == "metaclass" and _name_of(kw.value) == "ABCMeta":
            return True
    return False


def _has_strategy_base(cls: ast.ClassDef) -> bool:
    for base in cls.bases:
        name = _name_of(base) or ""
        if name.endswith("Strategy"):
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


__all__ = ["StrategyDetector"]
