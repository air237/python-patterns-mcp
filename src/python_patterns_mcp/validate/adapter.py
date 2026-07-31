"""Adapter validator — flags common Adapter pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue

_ADAPTEE_NAMES = {
    "_adaptee",
    "_adapted",
    "_legacy",
    "_target",
    "_wrapped",
    "adaptee",
    "adapted",
    "legacy",
}
_PUBLIC_ADAPTEE = {"adaptee", "adapted", "legacy"}


class AdapterValidator(PatternValidator):
    pattern = Pattern.ADAPTER

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            adaptee_attr = _find_adaptee_attribute(node)
            is_name_adapter = node.name.endswith("Adapter")
            if adaptee_attr is None and not is_name_adapter:
                continue

            # ── WARNING: adaptee attribute is public ──────────────────────
            if adaptee_attr in _PUBLIC_ADAPTEE:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Adapter {node.name!r} stores its adaptee as a "
                            f"public attribute {adaptee_attr!r}. Client code "
                            f"can reach past the adapter and call the "
                            f"incompatible interface directly."
                        ),
                        suggestion=(
                            f"Rename the attribute to _{adaptee_attr} so its "
                            f"private status is documented."
                        ),
                    )
                )

            # ── WARNING: adapter with adaptee but no delegation ──────────
            # Skip when the class also has MI (multiple bases) — class-adapter
            # via multiple inheritance delegates implicitly through super().
            # Also skip when the class inherits from *something* AND stores
            # the adaptee only for reference (Python's single-inheritance
            # class-adapter idiom, cf. resources/examples/adapter/peg.py).
            is_mi_class_adapter = len(node.bases) >= 2 and is_name_adapter
            is_inheritance_class_adapter = (
                len(node.bases) >= 1
                and is_name_adapter
                and _init_calls_super(node)
            )
            if (
                adaptee_attr is not None
                and not is_mi_class_adapter
                and not is_inheritance_class_adapter
            ):
                forwarding = _forwarding_methods(node, adaptee_attr)
                if not forwarding:
                    issues.append(
                        ValidationIssue(
                            pattern=self.pattern,
                            location=node.name,
                            line=node.lineno,
                            severity=Severity.WARNING,
                            message=(
                                f"Adapter-shaped class {node.name!r} stores "
                                f"an adaptee but no method delegates to it — "
                                f"the adaptee is effectively unreachable."
                            ),
                            suggestion=(
                                f"Add at least one method that calls "
                                f"self.{adaptee_attr}.<legacy_method>() to "
                                f"translate the legacy interface."
                            ),
                        )
                    )

            # ── INFO: name ends with Adapter but no adaptee attribute ────
            if is_name_adapter and adaptee_attr is None and len(node.bases) < 2:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=node.name,
                        line=node.lineno,
                        severity=Severity.INFO,
                        message=(
                            f"Class {node.name!r} is named like an Adapter "
                            f"but has neither an adaptee attribute nor "
                            f"multiple-inheritance shape. Either it isn't "
                            f"actually an Adapter, or the adaptee is being "
                            f"looked up dynamically (which hides intent)."
                        ),
                        suggestion=(
                            "Either hold the adaptee explicitly as "
                            "``self._adaptee`` in ``__init__``, or rename "
                            "the class if it isn't really an adapter."
                        ),
                    )
                )
        return issues


def _find_adaptee_attribute(cls: ast.ClassDef) -> str | None:
    init = _find_method(cls, "__init__")
    if init is None:
        return None
    arg_names = {a.arg for a in init.args.args[1:]}
    for stmt in ast.walk(init):
        if not isinstance(stmt, ast.Assign):
            continue
        for target in stmt.targets:
            if not (isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"):
                continue
            if isinstance(stmt.value, ast.Name) and stmt.value.id in arg_names:
                if target.attr in _ADAPTEE_NAMES:
                    return target.attr
    return None


def _forwarding_methods(cls: ast.ClassDef, adaptee_attr: str) -> set[str]:
    result: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Attribute)
                and sub.attr == adaptee_attr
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


def _init_calls_super(cls: ast.ClassDef) -> bool:
    """True iff the class's ``__init__`` invokes ``super().__init__(...)``."""
    init = _find_method(cls, "__init__")
    if init is None:
        return False
    for sub in ast.walk(init):
        if (
            isinstance(sub, ast.Call)
            and isinstance(sub.func, ast.Attribute)
            and sub.func.attr == "__init__"
            and isinstance(sub.func.value, ast.Call)
            and isinstance(sub.func.value.func, ast.Name)
            and sub.func.value.func.id == "super"
        ):
            return True
    return False


__all__ = ["AdapterValidator"]
