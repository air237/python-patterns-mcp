"""Strategy validator — flags strategy hierarchies with weak structure."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue


class StrategyValidator(PatternValidator):
    pattern = Pattern.STRATEGY

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        # Find candidate abstract strategy classes.
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        abstract_names: dict[str, ast.ClassDef] = {}
        for cls in classes:
            if cls.name.endswith("Strategy") and _has_abstract_method(cls):
                abstract_names[cls.name] = cls

        issues: list[ValidationIssue] = []
        for name, cls in abstract_names.items():
            # ── INFO: no concrete subclasses in this source ───────────────
            concrete = [
                c for c in classes
                if c is not cls
                and any(
                    isinstance(b, ast.Name) and b.id == name for b in c.bases
                )
            ]
            if not concrete:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.INFO,
                        message=(
                            f"Abstract strategy {cls.name!r} has no concrete "
                            f"subclasses in this source. A Strategy with zero "
                            f"variants is dead code."
                        ),
                        suggestion=(
                            "Either add at least two concrete strategies, or "
                            "consider whether you actually need a class hierarchy "
                            "(a plain callable parameter is often enough in Python)."
                        ),
                    )
                )

            # ── WARNING: abstract methods not marked @abstractmethod ──────
            for stmt in cls.body:
                if isinstance(stmt, ast.FunctionDef) and _body_is_pass_or_doc(stmt):
                    if not any(
                        (isinstance(d, ast.Name) and d.id == "abstractmethod")
                        or (isinstance(d, ast.Attribute) and d.attr == "abstractmethod")
                        for d in stmt.decorator_list
                    ):
                        issues.append(
                            ValidationIssue(
                                pattern=self.pattern,
                                location=f"{cls.name}.{stmt.name}",
                                line=stmt.lineno,
                                severity=Severity.WARNING,
                                message=(
                                    f"Method {stmt.name!r} on abstract strategy "
                                    f"has an empty body but is not @abstractmethod — "
                                    f"subclasses can forget to override it."
                                ),
                                suggestion=(
                                    "Decorate with @abstractmethod (and ensure the "
                                    "class inherits from abc.ABC)."
                                ),
                            )
                        )

        return issues


def _has_abstract_method(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef):
            for deco in stmt.decorator_list:
                name = deco.id if isinstance(deco, ast.Name) else (
                    deco.attr if isinstance(deco, ast.Attribute) else None
                )
                if name == "abstractmethod":
                    return True
    return False


def _body_is_pass_or_doc(fn: ast.FunctionDef) -> bool:
    """Return True if the function body is empty / pass / a docstring / Ellipsis."""
    body = fn.body
    if not body:
        return True
    # Skip leading docstring.
    if isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        body = body[1:]
    if not body:
        return True
    if len(body) == 1:
        node = body[0]
        if isinstance(node, ast.Pass):
            return True
        if (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and node.value.value is Ellipsis
        ):
            return True
    return False


__all__ = ["StrategyValidator"]
