"""Singleton validator — flags common pitfalls in singleton implementations."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue

_INSTANCE_NAMES = {"_instance", "_INSTANCE", "__instance", "_singleton", "_instances"}


class SingletonValidator(PatternValidator):
    pattern = Pattern.SINGLETON

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            if not _looks_like_singleton(node):
                continue
            issues.extend(self._check_class(node))
        return issues

    def _check_class(self, cls: ast.ClassDef) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []

        # ── ERROR: __new__ override re-runs __init__ on every call ─────────
        new_fn = _find_method(cls, "__new__")
        init_fn = _find_method(cls, "__init__")
        if new_fn is not None and init_fn is not None:
            issues.append(
                ValidationIssue(
                    pattern=self.pattern,
                    location=cls.name,
                    line=cls.lineno,
                    severity=Severity.WARNING,
                    message=(
                        "Singleton class defines both __new__ and __init__. "
                        "__init__ runs on every instantiation, not just the first, "
                        "so it can silently re-overwrite singleton state."
                    ),
                    suggestion=(
                        "Either guard __init__ with an 'if self._initialized: return' "
                        "check, or move initialisation into a private _initialize() "
                        "method called once from __new__."
                    ),
                )
            )

        # ── ERROR: no thread-safety in __new__ ─────────────────────────────
        if new_fn is not None and not _uses_lock(new_fn):
            issues.append(
                ValidationIssue(
                    pattern=self.pattern,
                    location=cls.name,
                    line=new_fn.lineno,
                    severity=Severity.WARNING,
                    message=(
                        "__new__ does not appear to use a threading.Lock. Two "
                        "threads calling the class concurrently can each create a "
                        "separate instance, breaking the singleton invariant."
                    ),
                    suggestion=(
                        "Add a class-level 'threading.Lock' and a double-checked "
                        "lock around the 'if cls._instance is None' branch."
                    ),
                )
            )

        # ── INFO: no get_instance / module-level alternative ──────────────
        if _find_method(cls, "get_instance") is None:
            issues.append(
                ValidationIssue(
                    pattern=self.pattern,
                    location=cls.name,
                    line=cls.lineno,
                    severity=Severity.INFO,
                    message=(
                        "No get_instance() classmethod found. Calling the class "
                        "directly works thanks to __new__, but get_instance() makes "
                        "the singleton intent explicit at call sites."
                    ),
                    suggestion=(
                        "Add 'def get_instance(cls) -> Self: return cls()' as a "
                        "@classmethod for readability."
                    ),
                )
            )

        return issues


def _looks_like_singleton(cls: ast.ClassDef) -> bool:
    """Cheap structural test — same heuristic as the detector."""
    for stmt in cls.body:
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if isinstance(target, ast.Name) and target.id in _INSTANCE_NAMES:
                    return True
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            if stmt.target.id in _INSTANCE_NAMES:
                return True
        elif isinstance(stmt, ast.FunctionDef) and stmt.name == "__new__":
            return True
    return False


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


def _uses_lock(fn: ast.FunctionDef) -> bool:
    for sub in ast.walk(fn):
        if isinstance(sub, ast.With):
            for item in sub.items:
                ctx = item.context_expr
                name = None
                if isinstance(ctx, ast.Attribute):
                    name = ctx.attr
                elif isinstance(ctx, ast.Name):
                    name = ctx.id
                if name and "lock" in name.lower():
                    return True
        if isinstance(sub, ast.Attribute) and "lock" in sub.attr.lower():
            return True
    return False


__all__ = ["SingletonValidator"]
