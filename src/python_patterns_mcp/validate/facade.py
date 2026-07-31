"""Facade validator — flags common Facade pattern pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue


class FacadeValidator(PatternValidator):
    pattern = Pattern.FACADE

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue

            subsystem_attrs = _find_owned_subsystem_attributes(node)
            if len(subsystem_attrs) < 3:
                continue

            # ── WARNING: any subsystem attribute is public ──────────────
            public_attrs = {a for a in subsystem_attrs if not a.startswith("_")}
            if public_attrs:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Facade {node.name!r} exposes subsystem "
                            f"attribute(s) {sorted(public_attrs)!r} publicly. "
                            f"Client code can reach past the facade and "
                            f"couple itself to the subsystem, defeating "
                            f"the abstraction."
                        ),
                        suggestion=(
                            "Rename each public subsystem attribute to "
                            "start with '_' so its private status is "
                            "documented."
                        ),
                    )
                )

            # ── INFO: facade has too many public methods (thin abstraction) ─
            public_methods = [
                m for m in node.body
                if isinstance(m, ast.FunctionDef)
                and not m.name.startswith("_")
                and m.name != "__init__"
            ]
            if len(public_methods) > 10:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.INFO,
                        message=(
                            f"Facade {node.name!r} exposes "
                            f"{len(public_methods)} public methods. "
                            f"Facades are supposed to hide subsystem "
                            f"complexity — an over-large public surface "
                            f"suggests the abstraction isn't small enough."
                        ),
                        suggestion=(
                            "Split the facade into several smaller facades, "
                            "each with a focused surface area."
                        ),
                    )
                )
        return issues


def _find_owned_subsystem_attributes(cls: ast.ClassDef) -> set[str]:
    init = _find_method(cls, "__init__")
    if init is None:
        return set()
    arg_names = {a.arg for a in init.args.args[1:]}
    found: set[str] = set()
    for stmt in ast.walk(init):
        if not isinstance(stmt, ast.Assign):
            continue
        for target in stmt.targets:
            if not (isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"):
                continue
            value = stmt.value
            if isinstance(value, ast.Call) and isinstance(value.func, (ast.Name, ast.Attribute)):
                fname = _name_of(value.func)
                if fname in {"list", "dict", "set", "tuple", "frozenset"}:
                    continue
                found.add(target.attr)
            elif isinstance(value, ast.Name) and value.id in arg_names:
                pass
    return found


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


__all__ = ["FacadeValidator"]
