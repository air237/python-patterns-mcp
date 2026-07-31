"""Detect Memento implementations.

Signals for the *originator*:

* class has a method named ``save`` / ``snapshot`` / ``create_memento``
  returning a value of some ``*Memento`` class
* class has a method named ``restore`` / ``rollback`` / ``set_memento``
  accepting a value of some ``*Memento`` class
* the returned/accepted class is defined in the same source and is
  frozen / immutable-ish (dataclass(frozen=True), NamedTuple, ...)
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_SAVE_NAMES = {"save", "snapshot", "create_memento", "backup"}
_RESTORE_NAMES = {"restore", "rollback", "set_memento", "recover"}


class MementoDetector(PatternDetector):
    pattern = Pattern.MEMENTO

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        # Collect all class names that look like Memento types.
        memento_names = {c.name for c in classes if c.name.endswith("Memento")}

        hits: list[DetectedPattern] = []
        for cls in classes:
            if cls.name.endswith("Memento"):
                continue  # skip the memento itself
            signals = self._analyse(cls, memento_names)
            if not signals:
                continue
            confidence = min(0.95, 0.5 + 0.15 * len(signals))
            hits.append(
                DetectedPattern(
                    pattern=self.pattern,
                    location=cls.name,
                    file=origin,
                    line=cls.lineno,
                    confidence=confidence,
                    signals=signals,
                )
            )
        return hits

    def _analyse(self, cls: ast.ClassDef, memento_names: set[str]) -> list[str]:
        save_fn = _find_method_by_name_set(cls, _SAVE_NAMES)
        restore_fn = _find_method_by_name_set(cls, _RESTORE_NAMES)
        if save_fn is None or restore_fn is None:
            return []

        # save returns a memento type.
        save_return = _return_type(save_fn)
        if save_return not in memento_names:
            return []

        # restore accepts a memento type.
        restore_arg_type = _first_arg_type(restore_fn)
        if restore_arg_type not in memento_names:
            return []

        return [
            f"{save_fn.name}() returns {save_return!r}",
            f"{restore_fn.name}({restore_arg_type!r}) accepts memento",
        ]


def _find_method_by_name_set(cls: ast.ClassDef, names: set[str]) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name in names:
            return stmt
    return None


def _return_type(fn: ast.FunctionDef) -> str | None:
    if fn.returns is not None:
        return _name_of(fn.returns)
    return None


def _first_arg_type(fn: ast.FunctionDef) -> str | None:
    for arg in fn.args.args[1:]:
        if arg.annotation is not None:
            return _name_of(arg.annotation)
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


__all__ = ["MementoDetector"]
