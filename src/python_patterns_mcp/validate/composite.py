"""Composite validator — flags common Composite pattern pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue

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
_PUBLIC_CHILDREN = {"children", "items", "nodes", "elements"}


class CompositeValidator(PatternValidator):
    pattern = Pattern.COMPOSITE

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            children_attr = _find_children_attribute(node)
            if children_attr is None:
                continue

            # ── WARNING: children collection is public ────────────────────
            if children_attr in _PUBLIC_CHILDREN:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Composite {node.name!r} stores its children "
                            f"collection as a public attribute "
                            f"{children_attr!r}. Client code can mutate the "
                            f"tree without going through the composite's "
                            f"add()/remove() API — invariants can silently "
                            f"break."
                        ),
                        suggestion=(
                            f"Rename the attribute to _{children_attr} and "
                            f"expose add/remove methods that maintain "
                            f"invariants (e.g. no cycles, unique children)."
                        ),
                    )
                )
        return issues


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


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


__all__ = ["CompositeValidator"]
