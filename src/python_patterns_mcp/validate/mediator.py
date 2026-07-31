"""Mediator validator — flags common Mediator pattern pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue

_MEDIATOR_ATTRS = {
    "_mediator",
    "_router",
    "_hub",
    "_broker",
    "_coordinator",
    "mediator",
    "router",
    "hub",
    "broker",
    "coordinator",
}
_PUBLIC_MEDIATOR = {"mediator", "router", "hub", "broker", "coordinator"}


class MediatorValidator(PatternValidator):
    pattern = Pattern.MEDIATOR

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        # Locate concrete mediator classes (classes that implement a
        # non-abstract ``notify``/``broadcast``/``send`` method).
        mediator_names: set[str] = set()
        for cls in classes:
            if _has_abstract_method(cls):
                continue
            method_names = {m.name for m in cls.body if isinstance(m, ast.FunctionDef)}
            if method_names & {"notify", "broadcast", "send_from"}:
                mediator_names.add(cls.name)

        issues: list[ValidationIssue] = []
        for cls in classes:
            mediator_attr = _find_mediator_attribute(cls)
            if mediator_attr is None:
                continue

            # ── WARNING: colleague stores mediator publicly ──────────
            if mediator_attr in _PUBLIC_MEDIATOR:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Colleague {cls.name!r} exposes its mediator "
                            f"reference as a public attribute "
                            f"{mediator_attr!r}. Other colleagues can reach "
                            f"in and bypass the mediator, defeating the "
                            f"pattern."
                        ),
                        suggestion=(
                            f"Rename the attribute to _{mediator_attr} so "
                            f"its private status is documented."
                        ),
                    )
                )

            # ── INFO: colleague talks directly to other colleagues ───
            if _talks_to_other_colleagues(cls, mediator_attr, classes):
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.INFO,
                        message=(
                            f"Colleague {cls.name!r} references another "
                            f"colleague directly (not via the mediator). "
                            f"Direct references are exactly what Mediator "
                            f"tries to prevent."
                        ),
                        suggestion=(
                            "Route the communication through the mediator: "
                            f"``self.{mediator_attr}.notify(self, ...)``."
                        ),
                    )
                )

        return issues


def _has_abstract_method(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        for deco in stmt.decorator_list:
            if _name_of(deco) == "abstractmethod":
                return True
    return False


def _find_mediator_attribute(cls: ast.ClassDef) -> str | None:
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
                if target.attr in _MEDIATOR_ATTRS:
                    return target.attr
    return None


def _talks_to_other_colleagues(
    cls: ast.ClassDef, mediator_attr: str, classes: list[ast.ClassDef]
) -> bool:
    """Best-effort: does the class call a method whose receiver's *type*
    (from a type annotation) is another class in the source that ISN'T
    the mediator?"""
    known_class_names = {c.name for c in classes}
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        arg_types: dict[str, str] = {}
        for arg in stmt.args.args[1:]:
            if arg.annotation is not None:
                t = _name_of(arg.annotation)
                if t is not None and t in known_class_names:
                    arg_types[arg.arg] = t
        for sub in ast.walk(stmt):
            if not isinstance(sub, ast.Call):
                continue
            if not isinstance(sub.func, ast.Attribute):
                continue
            recv = sub.func.value
            if not isinstance(recv, ast.Name):
                continue
            if recv.id in arg_types and arg_types[recv.id] != _find_mediator_type(cls):
                # We consider this a direct colleague call ONLY if the arg's
                # type is one of the class-defined types (heuristic).
                return True
    return False


def _find_mediator_type(cls: ast.ClassDef) -> str | None:
    init = _find_method(cls, "__init__")
    if init is None:
        return None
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
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


__all__ = ["MediatorValidator"]
