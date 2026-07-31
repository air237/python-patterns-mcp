"""Visitor validator — flags Visitor pattern pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue


class VisitorValidator(PatternValidator):
    pattern = Pattern.VISITOR

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        visitors: dict[str, tuple[ast.ClassDef, set[str]]] = {}
        for cls in classes:
            visit_methods = _abstract_visit_methods(cls)
            if len(visit_methods) >= 2:
                visitors[cls.name] = (cls, visit_methods)

        issues: list[ValidationIssue] = []
        for name, (cls, visit_methods) in visitors.items():
            # Find concrete visitor subclasses.
            concretes = [
                c for c in classes
                if c is not cls
                and any(_name_of(b) == name for b in c.bases)
            ]

            # ── WARNING: concrete visitor is missing visit_* methods ─────
            for c in concretes:
                sub_methods = {
                    m.name for m in c.body if isinstance(m, ast.FunctionDef)
                }
                missing = visit_methods - sub_methods
                if missing:
                    issues.append(
                        ValidationIssue(
                            pattern=self.pattern,
                            location=c.name,
                            line=c.lineno,
                            severity=Severity.WARNING,
                            message=(
                                f"Concrete visitor {c.name!r} does not "
                                f"override {sorted(missing)!r}. Elements "
                                f"of the corresponding type will trigger "
                                f"a TypeError at runtime."
                            ),
                            suggestion=(
                                f"Implement {sorted(missing)!r} on "
                                f"{c.name!r}. If the operation genuinely "
                                "doesn't apply to that element type, raise "
                                "NotImplementedError with an explanatory "
                                "message rather than leaving the abstract "
                                "method unimplemented."
                            ),
                        )
                    )

            # ── WARNING: no elements dispatch to this visitor ─────────────
            if not _has_dispatching_element(classes, name):
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Visitor {cls.name!r} has abstract visit_* "
                            f"methods but no element class in this source "
                            f"calls ``visitor.visit_*(self)`` in accept()."
                        ),
                        suggestion=(
                            "Ensure each element type has an accept("
                            f"visitor: {cls.name}) method that dispatches "
                            "to the appropriate visit_* method."
                        ),
                    )
                )

        return issues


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


def _has_dispatching_element(classes: list[ast.ClassDef], visitor_name: str) -> bool:
    for cls in classes:
        accept = _find_method(cls, "accept")
        if accept is None:
            continue
        # accept's first non-self arg must be annotated with the visitor type.
        visitor_arg_type: str | None = None
        for arg in accept.args.args[1:]:
            if arg.annotation is not None:
                visitor_arg_type = _name_of(arg.annotation)
                break
        if visitor_arg_type != visitor_name:
            continue
        for sub in ast.walk(accept):
            if (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and sub.func.attr.startswith("visit_")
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


__all__ = ["VisitorValidator"]
