"""Command validator — flags common Command pattern pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue


class CommandValidator(PatternValidator):
    pattern = Pattern.COMMAND

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        abstract_commands: dict[str, ast.ClassDef] = {}
        for cls in classes:
            if not cls.name.endswith("Command"):
                continue
            execute = _find_method(cls, "execute")
            if execute is None:
                continue
            if _is_abstract(execute) or _has_abstract_method(cls):
                abstract_commands[cls.name] = cls

        issues: list[ValidationIssue] = []
        for name, cls in abstract_commands.items():
            concretes = [
                c for c in classes
                if c is not cls
                and any(_name_of(b) == name for b in c.bases)
            ]

            # ── WARNING: no concrete commands ─────────────────────────────
            if not concretes:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Abstract Command {cls.name!r} has no concrete "
                            f"subclasses in this source. A Command with zero "
                            f"variants is dead code."
                        ),
                        suggestion=(
                            "Add at least one concrete command class that "
                            "implements execute() (and undo() if the "
                            "invoker supports it)."
                        ),
                    )
                )
                continue

            # ── INFO: some concrete commands are missing undo() ────────────
            missing_undo = [c for c in concretes if _find_method(c, "undo") is None]
            has_undo = [c for c in concretes if _find_method(c, "undo") is not None]
            if has_undo and missing_undo:
                for c in missing_undo:
                    issues.append(
                        ValidationIssue(
                            pattern=self.pattern,
                            location=c.name,
                            line=c.lineno,
                            severity=Severity.INFO,
                            message=(
                                f"Concrete command {c.name!r} does not "
                                f"implement undo(), but sibling commands do. "
                                f"An invoker that offers undo/redo will silently "
                                f"skip this one."
                            ),
                            suggestion=(
                                "Either add an undo() implementation to "
                                f"{c.name!r} (even a no-op with a comment "
                                "explaining why) or drop undo() from the base "
                                "class if undo isn't part of the contract."
                            ),
                        )
                    )

            # ── INFO: no receiver reference stored ────────────────────────
            for c in concretes:
                if not _stores_any_attribute(c):
                    issues.append(
                        ValidationIssue(
                            pattern=self.pattern,
                            location=c.name,
                            line=c.lineno,
                            severity=Severity.INFO,
                            message=(
                                f"Concrete command {c.name!r} stores no "
                                f"attributes in __init__. Commands usually "
                                f"hold a receiver reference plus any "
                                f"parameters needed to execute the action."
                            ),
                            suggestion=(
                                "If the command really is parameter-less, a "
                                "plain function is simpler than a class. Use "
                                "a class only when the command carries state."
                            ),
                        )
                    )

        return issues


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


def _is_abstract(fn: ast.FunctionDef) -> bool:
    for deco in fn.decorator_list:
        n = _name_of(deco)
        if n == "abstractmethod":
            return True
    return False


def _has_abstract_method(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and _is_abstract(stmt):
            return True
    return False


def _stores_any_attribute(cls: ast.ClassDef) -> bool:
    """Return True iff ``__init__`` (or a @dataclass) declares any state."""
    # @dataclass with fields (any AnnAssign at class body level).
    is_dataclass = any(
        _name_of(d) == "dataclass" for d in cls.decorator_list
    )
    if is_dataclass:
        for stmt in cls.body:
            if isinstance(stmt, ast.AnnAssign):
                return True
    init = _find_method(cls, "__init__")
    if init is None:
        return False
    for stmt in ast.walk(init):
        if isinstance(stmt, ast.Assign):
            for t in stmt.targets:
                if (
                    isinstance(t, ast.Attribute)
                    and isinstance(t.value, ast.Name)
                    and t.value.id == "self"
                ):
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


__all__ = ["CommandValidator"]
