"""Bridge validator — flags Bridge pattern pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue

_IMPLEMENTOR_NAMES = {
    "_implementor",
    "_impl",
    "_implementation",
    "_backend",
    "_device",
    "_platform",
    "_engine",
    "implementor",
    "impl",
    "implementation",
    "backend",
    "device",
    "platform",
    "engine",
}
_PUBLIC_IMPL = {"implementor", "impl", "implementation", "backend", "device", "platform", "engine"}


class BridgeValidator(PatternValidator):
    pattern = Pattern.BRIDGE

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            impl_attr = _find_implementor_attribute(node)
            if impl_attr is None:
                continue

            # ── WARNING: public implementor ──────────────────────────
            if impl_attr in _PUBLIC_IMPL:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Bridge abstraction {node.name!r} stores its "
                            f"implementor as a public attribute {impl_attr!r}. "
                            f"Client code can reach past the abstraction and "
                            f"call the low-level implementor directly, "
                            f"defeating the Bridge."
                        ),
                        suggestion=(
                            f"Rename the attribute to _{impl_attr} so its "
                            f"private status is documented."
                        ),
                    )
                )
        return issues


def _find_implementor_attribute(cls: ast.ClassDef) -> str | None:
    init = _find_method(cls, "__init__")
    if init is None:
        return None
    arg_names = {a.arg for a in init.args.args[1:]}
    # Require type annotations — otherwise we'd flag every composition.
    typed_args = {a.arg for a in init.args.args[1:] if a.annotation is not None}
    for stmt in ast.walk(init):
        if not isinstance(stmt, ast.Assign):
            continue
        for target in stmt.targets:
            if not (isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"):
                continue
            if isinstance(stmt.value, ast.Name) and stmt.value.id in typed_args:
                if target.attr in _IMPLEMENTOR_NAMES:
                    return target.attr
    return None


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


__all__ = ["BridgeValidator"]
