"""Template Method validator — flags Template Method pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue


class TemplateMethodValidator(PatternValidator):
    pattern = Pattern.TEMPLATE_METHOD

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        issues: list[ValidationIssue] = []

        for cls in classes:
            hooks = _abstract_method_names(cls)
            if not hooks:
                continue
            templates = _find_template_methods(cls, hooks)
            if not templates:
                continue

            # ── INFO: template method not marked @final ────────────────────
            for template_name in templates:
                fn = _find_method(cls, template_name)
                if fn is None:
                    continue
                if not _has_final_decorator(fn):
                    issues.append(
                        ValidationIssue(
                            pattern=self.pattern,
                            location=f"{cls.name}.{template_name}",
                            line=fn.lineno,
                            severity=Severity.INFO,
                            message=(
                                f"Template method {template_name!r} is not "
                                f"decorated with ``@typing.final``. Subclasses "
                                f"can silently override it and break the "
                                f"invariant step order the pattern promises."
                            ),
                            suggestion=(
                                "Decorate the template method with "
                                "``@final`` from ``typing`` so type-checkers "
                                "flag any subclass that tries to override it."
                            ),
                        )
                    )

            # ── WARNING: subclass overrides a template method ──────────────
            for sub in classes:
                if sub is cls:
                    continue
                if not any(_name_of(b) == cls.name for b in sub.bases):
                    continue
                for stmt in sub.body:
                    if isinstance(stmt, ast.FunctionDef) and stmt.name in templates:
                        issues.append(
                            ValidationIssue(
                                pattern=self.pattern,
                                location=f"{sub.name}.{stmt.name}",
                                line=stmt.lineno,
                                severity=Severity.WARNING,
                                message=(
                                    f"Subclass {sub.name!r} overrides the "
                                    f"template method {stmt.name!r} of "
                                    f"{cls.name!r}. Overriding the template "
                                    f"breaks the invariant step order the "
                                    f"pattern is supposed to enforce."
                                ),
                                suggestion=(
                                    "Move the differing behaviour into a hook "
                                    f"method (an @abstractmethod on {cls.name!r} "
                                    "that subclasses override) instead of "
                                    "rewriting the template."
                                ),
                            )
                        )

        return issues


def _abstract_method_names(cls: ast.ClassDef) -> set[str]:
    names: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        for deco in stmt.decorator_list:
            if _name_of(deco) == "abstractmethod":
                names.add(stmt.name)
                break
    return names


def _find_template_methods(cls: ast.ClassDef, hooks: set[str]) -> set[str]:
    templates: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in hooks or stmt.name.startswith("__"):
            continue
        if any(_name_of(d) == "abstractmethod" for d in stmt.decorator_list):
            continue

        called_hooks: set[str] = set()
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and isinstance(sub.func.value, ast.Name)
                and sub.func.value.id == "self"
                and sub.func.attr in hooks
            ):
                called_hooks.add(sub.func.attr)
        if len(called_hooks) >= 2:
            templates.add(stmt.name)
    return templates


def _has_final_decorator(fn: ast.FunctionDef) -> bool:
    for deco in fn.decorator_list:
        if _name_of(deco) == "final":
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
    return None


__all__ = ["TemplateMethodValidator"]
