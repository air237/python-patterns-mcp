"""Builder validator — flags fluent-chain pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue


class BuilderValidator(PatternValidator):
    pattern = Pattern.BUILDER

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef) or not node.name.endswith("Builder"):
                continue
            issues.extend(self._check_class(node))
        return issues

    def _check_class(self, cls: ast.ClassDef) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []

        # ── ERROR: setter that doesn't return self → broken fluent chain ──
        for stmt in cls.body:
            if not isinstance(stmt, ast.FunctionDef):
                continue
            if stmt.name in {"__init__", "build"} or stmt.name.startswith("_"):
                continue
            # If the method body has at least one assignment to self.x, it's
            # almost certainly a setter — check that it returns self.
            has_self_assign = any(
                isinstance(s, ast.Assign)
                and any(
                    isinstance(t, ast.Attribute)
                    and isinstance(t.value, ast.Name)
                    and t.value.id == "self"
                    for t in s.targets
                )
                for s in ast.walk(stmt)
            )
            if has_self_assign and not _returns_self(stmt):
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=f"{cls.name}.{stmt.name}",
                        line=stmt.lineno,
                        severity=Severity.ERROR,
                        message=(
                            f"Builder method {stmt.name!r} writes to self but does "
                            f"not return self — fluent chaining will break."
                        ),
                        suggestion=(
                            f"End {stmt.name} with 'return self' to enable "
                            f"builder.{stmt.name}(...).next_step(...)."
                        ),
                    )
                )

        # ── INFO: no build() method ───────────────────────────────────────
        if not any(
            isinstance(s, ast.FunctionDef) and (s.name == "build" or s.name.startswith("build_"))
            for s in cls.body
        ):
            issues.append(
                ValidationIssue(
                    pattern=self.pattern,
                    location=cls.name,
                    line=cls.lineno,
                    severity=Severity.WARNING,
                    message="Builder class has no build()/build_*() method.",
                    suggestion=(
                        "Add a build() method that performs cross-field validation "
                        "and constructs the immutable product."
                    ),
                )
            )

        return issues


def _returns_self(fn: ast.FunctionDef) -> bool:
    """True iff every Return statement returns the bare ``self`` name."""
    returns = [s for s in ast.walk(fn) if isinstance(s, ast.Return)]
    if not returns:
        # Implicit ``return None`` — definitely not fluent.
        return False
    return all(
        isinstance(r.value, ast.Name) and r.value.id == "self" for r in returns
    )


__all__ = ["BuilderValidator"]
