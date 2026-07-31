"""Detect Composite implementations.

Signals for the composite class (leaves are usually easy to spot separately):

* class stores a children collection typed as its own base component
  (``self._children: list[Component]`` or ``self.children: list[...]``)
* class has an ``add``/``append``/``add_child`` method that mutates
  the children collection
* at least one method iterates over the children and delegates the *same*
  operation recursively (recursion is Composite's defining move)
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_CHILDREN_NAMES = {
    "_children",
    "children",
    "_items",
    "items",
    "_nodes",
    "nodes",
    "_elements",
    "elements",
}
_ADD_NAMES = {"add", "add_child", "append", "attach", "insert"}


class CompositeDetector(PatternDetector):
    pattern = Pattern.COMPOSITE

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

        children_attr = _find_children_attribute(cls)
        if children_attr is None:
            return []

        signals.append(f"stores children as {children_attr!r}")

        # Has an add-like method.
        add_methods = _add_methods(cls)
        if add_methods:
            signals.append(
                "add-like method(s) mutate the children collection: "
                + ", ".join(sorted(add_methods))
            )

        # Recursive delegation: a method that iterates children and calls
        # the same method on each child.
        recursive = _recursive_delegation_methods(cls, children_attr)
        if recursive:
            signals.append(
                f"{len(recursive)} method(s) delegate recursively over children: "
                + ", ".join(sorted(recursive))
            )

        # We require add-methods *or* recursive delegation — otherwise it's
        # just plain composition.
        if not add_methods and not recursive:
            return []
        return signals


def _find_children_attribute(cls: ast.ClassDef) -> str | None:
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
                if target.attr in _CHILDREN_NAMES:
                    return target.attr
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Attribute):
            if (
                isinstance(stmt.target.value, ast.Name)
                and stmt.target.value.id == "self"
                and stmt.target.attr in _CHILDREN_NAMES
            ):
                return stmt.target.attr
    return None


def _add_methods(cls: ast.ClassDef) -> set[str]:
    names: set[str] = set()
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name in _ADD_NAMES:
            names.add(stmt.name)
    return names


def _recursive_delegation_methods(
    cls: ast.ClassDef, children_attr: str
) -> set[str]:
    """Return the names of methods that iterate ``self.<children_attr>``
    and call the same method on each element."""
    result: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name.startswith("_") or stmt.name in _ADD_NAMES:
            continue

        # Walk the body — look for a Call of the form ``child.<same_method_name>(...)``
        # somewhere inside a construct that iterates ``self.<children_attr>``.
        if _method_recurses_on_children(stmt, children_attr):
            result.add(stmt.name)
    return result


def _method_recurses_on_children(fn: ast.FunctionDef, children_attr: str) -> bool:
    """Best-effort: does the method's body call ``.<fn.name>(...)`` on
    every element of ``self.<children_attr>``?"""
    for sub in ast.walk(fn):
        iters: list[ast.expr] = []
        bodies: list[ast.AST] = []
        if isinstance(sub, ast.For):
            iters.append(sub.iter)
            bodies.extend(sub.body)
        elif isinstance(sub, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
            for gen in sub.generators:
                iters.append(gen.iter)
            bodies.append(sub.elt)
        elif isinstance(sub, ast.DictComp):
            for gen in sub.generators:
                iters.append(gen.iter)
            bodies.extend([sub.key, sub.value])
        else:
            continue

        for it in iters:
            if not _iterates_children(it, children_attr):
                continue
            # Inside the loop body / comprehension expression, is there
            # ``<var>.<fn.name>(...)``?
            for body_node in bodies:
                for inner in ast.walk(body_node):
                    if (
                        isinstance(inner, ast.Call)
                        and isinstance(inner.func, ast.Attribute)
                        and inner.func.attr == fn.name
                    ):
                        return True
    return False


def _iterates_children(iter_expr: ast.expr, children_attr: str) -> bool:
    # ``self.<children_attr>`` or ``self.<children_attr>.something(...)``
    if (
        isinstance(iter_expr, ast.Attribute)
        and iter_expr.attr == children_attr
        and isinstance(iter_expr.value, ast.Name)
        and iter_expr.value.id == "self"
    ):
        return True
    if isinstance(iter_expr, ast.Call):
        return _iterates_children(iter_expr.func, children_attr)
    return False


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


__all__ = ["CompositeDetector"]
