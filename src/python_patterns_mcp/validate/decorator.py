"""Decorator (GoF) validator — flags common decorator pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue

_WRAPPEE_NAMES = {
    "_wrappee",
    "_wrapped",
    "_component",
    "_delegate",
    "_inner",
    "_target",
}


class DecoratorValidator(PatternValidator):
    pattern = Pattern.DECORATOR

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            wrappee = _find_wrappee_attribute(node)
            if wrappee is None:
                continue

            # ── WARNING: wrappee stored as public attribute ────────────────
            if not wrappee.startswith("_"):
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Decorator {node.name!r} stores its wrappee as "
                            f"a public attribute {wrappee!r}. Callers can "
                            f"reach past the decorator and bypass its added "
                            f"behaviour."
                        ),
                        suggestion=(
                            f"Rename the attribute to _{wrappee.lstrip('_')} "
                            f"(single leading underscore) so its private "
                            f"status is documented."
                        ),
                    )
                )

            # ── WARNING: no method forwards to the wrappee ────────────────
            forwarding = _forwarding_methods(node, wrappee)
            if not forwarding:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Decorator-shaped class {node.name!r} stores a "
                            f"wrappee but no method delegates to it — the "
                            f"wrapped object is effectively unreachable."
                        ),
                        suggestion=(
                            "Add at least one method that calls "
                            f"self.{wrappee}.<method>() to preserve the "
                            "wrappee's behaviour."
                        ),
                    )
                )

            # ── INFO: doesn't share a common base with its wrappee ────────
            init = _find_method(node, "__init__")
            wrappee_type = _wrappee_annotation(init) if init else None
            base_names = {_name_of(b) for b in node.bases}
            base_names.discard(None)
            if (
                wrappee_type
                and wrappee_type not in base_names
                and "object" not in base_names
                and not any(
                    b_name is not None and b_name.endswith("Decorator")
                    for b_name in base_names
                )
            ):
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.INFO,
                        message=(
                            f"Decorator {node.name!r} does not share the "
                            f"wrappee's type ({wrappee_type!r}) as a base "
                            f"class. Client code that expects a "
                            f"{wrappee_type!r} won't accept the decorated "
                            f"object."
                        ),
                        suggestion=(
                            f"Inherit from {wrappee_type} (directly or via a "
                            f"shared base) so decorated instances are "
                            f"substitutable for the wrappee."
                        ),
                    )
                )
        return issues


def _find_wrappee_attribute(cls: ast.ClassDef) -> str | None:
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
                # Accept both canonical private names *and* the public
                # equivalents (so we can warn about the latter).
                if target.attr in _WRAPPEE_NAMES or _looks_like_wrappee(target.attr):
                    return target.attr
    return None


def _looks_like_wrappee(name: str) -> bool:
    lower = name.lower().lstrip("_")
    return lower in {"wrappee", "wrapped", "component", "delegate", "inner", "target"}


def _forwarding_methods(cls: ast.ClassDef, wrappee_attr: str) -> set[str]:
    result: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Attribute)
                and sub.attr == wrappee_attr
                and isinstance(sub.value, ast.Name)
                and sub.value.id == "self"
            ):
                result.add(stmt.name)
                break
    return result


def _wrappee_annotation(init: ast.FunctionDef) -> str | None:
    for arg in init.args.args[1:]:
        if arg.annotation is not None:
            return _name_of(arg.annotation)
    return None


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


__all__ = ["DecoratorValidator"]
