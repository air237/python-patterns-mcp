"""State validator — flags common State pattern pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue


class StateValidator(PatternValidator):
    pattern = Pattern.STATE

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        abstract_states: dict[str, ast.ClassDef] = {}
        for cls in classes:
            if cls.name.endswith("State") and _has_abstract_method(cls):
                abstract_states[cls.name] = cls

        issues: list[ValidationIssue] = []
        for name, cls in abstract_states.items():
            concretes = [
                c for c in classes
                if c is not cls
                and any(_name_of(b) == name for b in c.bases)
            ]

            # ── WARNING: no concrete states in same source ─────────────────
            if not concretes:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Abstract State {cls.name!r} has no concrete "
                            f"state subclasses in this source. A State with "
                            f"zero variants is dead code."
                        ),
                        suggestion=(
                            "Add at least two concrete state classes that "
                            "override the abstract state methods."
                        ),
                    )
                )
                continue

            # ── INFO: no state transitions detected ────────────────────────
            transitions = 0
            for cc in concretes:
                for stmt in ast.walk(cc):
                    if isinstance(stmt, ast.Assign):
                        for t in stmt.targets:
                            if isinstance(t, ast.Attribute) and t.attr == "_state":
                                transitions += 1
            if transitions == 0:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.INFO,
                        message=(
                            f"No state transitions detected — no concrete "
                            f"state assigns to ``._state``. Without "
                            f"transitions, State collapses into Strategy."
                        ),
                        suggestion=(
                            "Have concrete states reassign the context's "
                            "``_state`` attribute to move the FSM forward, "
                            "e.g. ``ctx._state = NextState()``."
                        ),
                    )
                )

        return issues


def _has_abstract_method(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        for deco in stmt.decorator_list:
            n = _name_of(deco)
            if n == "abstractmethod":
                return True
    return False


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _name_of(node.func)
    return None


__all__ = ["StateValidator"]
