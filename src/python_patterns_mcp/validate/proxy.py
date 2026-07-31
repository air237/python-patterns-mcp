"""Proxy validator — flags common Proxy pattern pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue

_SUBJECT_NAMES = {
    "_subject",
    "_real",
    "_real_subject",
    "_target",
    "_backing",
    "_delegate",
    # public forms (validator uses these to warn):
    "subject",
    "real",
    "target",
}
_PUBLIC_SUBJECT = {"subject", "real", "target"}


class ProxyValidator(PatternValidator):
    pattern = Pattern.PROXY

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            subject_attr = _find_subject_attribute(node)
            if subject_attr is None:
                continue

            # ── WARNING: public subject attribute ─────────────────────────
            if subject_attr in _PUBLIC_SUBJECT:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Proxy {node.name!r} stores its subject as a "
                            f"public attribute {subject_attr!r}. Client code "
                            f"can reach past the proxy and bypass whatever "
                            f"access control / lazy-loading / caching the "
                            f"proxy adds."
                        ),
                        suggestion=(
                            f"Rename the attribute to _{subject_attr} so its "
                            f"private status is documented."
                        ),
                    )
                )

            # ── INFO: proxy with subject but no delegation ───────────────
            forwarding = _forwarding_methods(node, subject_attr)
            if not forwarding:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.INFO,
                        message=(
                            f"Proxy-shaped class {node.name!r} stores a "
                            f"subject reference but no method delegates to "
                            f"it — the proxy has no real effect."
                        ),
                        suggestion=(
                            "Add at least one method that calls "
                            f"self.{subject_attr}.<method>() so the proxy "
                            "actually forwards requests."
                        ),
                    )
                )
        return issues


def _find_subject_attribute(cls: ast.ClassDef) -> str | None:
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
                if target.attr in _SUBJECT_NAMES:
                    return target.attr
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Attribute):
            t = stmt.target
            if (
                isinstance(t.value, ast.Name)
                and t.value.id == "self"
                and t.attr in _SUBJECT_NAMES
            ):
                return t.attr
    return None


def _forwarding_methods(cls: ast.ClassDef, subject_attr: str) -> set[str]:
    result: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Attribute)
                and sub.attr == subject_attr
                and isinstance(sub.value, ast.Name)
                and sub.value.id == "self"
            ):
                result.add(stmt.name)
                break
    return result


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


__all__ = ["ProxyValidator"]
