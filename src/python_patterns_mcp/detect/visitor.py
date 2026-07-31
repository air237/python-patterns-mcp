"""Detect Visitor implementations.

Signals for the *Visitor* base class:

* class has ≥2 abstract methods whose names start with ``visit_``
* each abstract method takes a *typed* element parameter
* there's at least one *element* class in the same source that has an
  ``accept(visitor: <this-visitor-type>)`` method delegating to
  ``visitor.visit_<something>(self)``

The detector flags the abstract Visitor base — that's the pattern
participant clients extend.
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector


class VisitorDetector(PatternDetector):
    pattern = Pattern.VISITOR

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        # Find abstract Visitor bases.
        visitors: dict[str, tuple[ast.ClassDef, set[str]]] = {}
        for cls in classes:
            visit_methods = _abstract_visit_methods(cls)
            if len(visit_methods) < 2:
                continue
            visitors[cls.name] = (cls, visit_methods)

        if not visitors:
            return []

        # Elements: classes with an accept(visitor) method that calls
        # ``visitor.visit_<something>``.
        element_count = _count_elements(classes, visitors.keys())

        hits: list[DetectedPattern] = []
        for name, (cls, visit_methods) in visitors.items():
            # Concrete visitor subclasses.
            concretes = [
                c for c in classes
                if c is not cls
                and any(_name_of(b) == name for b in c.bases)
            ]

            elem_count = element_count.get(name, 0)
            signals = [
                f"{len(visit_methods)} abstract visit_* method(s): "
                + ", ".join(sorted(visit_methods)),
                f"{len(concretes)} concrete visitor subclass(es)",
                f"{elem_count} element class(es) call visitor.visit_* in accept()",
            ]
            confidence = 0.5 + 0.1 * min(len(concretes), 3)
            if elem_count >= 2:
                confidence += 0.1
            if elem_count == 0:
                confidence -= 0.2
            confidence = max(0.1, min(0.95, confidence))

            if elem_count >= 1 and concretes:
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


def _abstract_visit_methods(cls: ast.ClassDef) -> set[str]:
    names: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if not stmt.name.startswith("visit_"):
            continue
        for deco in stmt.decorator_list:
            if _name_of(deco) == "abstractmethod":
                names.add(stmt.name)
                break
    return names


def _count_elements(
    classes: list[ast.ClassDef], visitor_names
) -> dict[str, int]:
    """Return {visitor_name: number_of_elements_dispatching_to_it}."""
    counts: dict[str, int] = {n: 0 for n in visitor_names}
    for cls in classes:
        accept = _find_method(cls, "accept")
        if accept is None:
            continue
        visitor_arg_type: str | None = None
        for arg in accept.args.args[1:]:
            if arg.annotation is not None:
                visitor_arg_type = _name_of(arg.annotation)
                break
        if visitor_arg_type is None or visitor_arg_type not in counts:
            continue
        # Does the body call ``<something>.visit_...``?
        for sub in ast.walk(accept):
            if (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and sub.func.attr.startswith("visit_")
            ):
                counts[visitor_arg_type] += 1
                break
    return counts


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
        # Handle forward references: ``visitor: "ShapeVisitor"``.
        return node.value
    return None


__all__ = ["VisitorDetector"]
