"""Chain of Responsibility validator — flags common CoR pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue

_NEXT_NAMES = {
    "_next",
    "_successor",
    "_next_handler",
    "next_handler",
    "successor",
    "next",
}
_PUBLIC_NEXT = {"next_handler", "successor", "next"}
_HANDLE_NAMES = {"handle", "process", "dispatch"}


class ChainOfResponsibilityValidator(PatternValidator):
    pattern = Pattern.CHAIN_OF_RESPONSIBILITY

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            next_attr = _find_next_attribute(node)
            if next_attr is None:
                continue

            # ── WARNING: next attribute is public ─────────────────────
            if next_attr in _PUBLIC_NEXT:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Handler {node.name!r} stores its next link "
                            f"as a public attribute {next_attr!r}. Client "
                            f"code can rewire the chain without going "
                            f"through set_next(), corrupting the chain's "
                            f"invariants."
                        ),
                        suggestion=(
                            f"Rename the attribute to _{next_attr} and "
                            f"expose a set_next() method for chain wiring."
                        ),
                    )
                )

            # ── INFO: handle-like method exists but doesn't forward ──
            forwards = _method_forwards_to_next(node, next_attr)
            if not forwards:
                any_handle = any(
                    isinstance(m, ast.FunctionDef) and m.name in _HANDLE_NAMES
                    for m in node.body
                )
                if any_handle:
                    issues.append(
                        ValidationIssue(
                            pattern=self.pattern,
                            location=node.name,
                            line=node.lineno,
                            severity=Severity.INFO,
                            message=(
                                f"Handler {node.name!r} has a next-handler "
                                f"reference but no method forwards to "
                                f"``self.{next_attr}.handle(...)``. Requests "
                                f"the handler can't satisfy will be silently "
                                f"dropped instead of being passed along."
                            ),
                            suggestion=(
                                "Forward unhandled requests: "
                                f"``if self.{next_attr} is not None: "
                                f"return self.{next_attr}.handle(request)``."
                            ),
                        )
                    )

        return issues


def _find_next_attribute(cls: ast.ClassDef) -> str | None:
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
                if target.attr in _NEXT_NAMES:
                    return target.attr
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Attribute):
            t = stmt.target
            if (
                isinstance(t.value, ast.Name)
                and t.value.id == "self"
                and t.attr in _NEXT_NAMES
            ):
                return t.attr
    return None


def _method_forwards_to_next(cls: ast.ClassDef, next_attr: str) -> bool:
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and isinstance(sub.func.value, ast.Attribute)
                and sub.func.value.attr == next_attr
                and isinstance(sub.func.value.value, ast.Name)
                and sub.func.value.value.id == "self"
            ):
                return True
    return False


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


__all__ = ["ChainOfResponsibilityValidator"]
