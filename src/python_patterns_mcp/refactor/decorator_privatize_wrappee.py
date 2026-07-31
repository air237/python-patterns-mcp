"""decorator-privatize-wrappee — rename a decorator's public wrappee
attribute to a single-underscore-prefixed name, so callers can't reach past
the decorator to the wrapped object.

Idempotent: a second invocation is a no-op.

This is the Python equivalent of Java's ``decorator-make-wrapped-final``:
Python has no ``final`` for fields, but the leading-underscore convention
signals "private, hands off" — good enough for the same intent.
"""

from __future__ import annotations

import ast

from .base import Refactoring, RefactoringResult

_PUBLIC_WRAPPEE_NAMES = {
    "wrappee",
    "wrapped",
    "component",
    "delegate",
    "inner",
    "target",
}


class DecoratorPrivatizeWrappee(Refactoring):
    refactoring_id = "decorator-privatize-wrappee"

    def apply(self, source: str) -> RefactoringResult:
        log: list[str] = []
        tree = ast.parse(source)
        changed = False

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            public_attr = _find_public_wrappee(node)
            if public_attr is None:
                continue

            new_attr = f"_{public_attr}"
            # Rename every reference of ``self.<public_attr>`` inside the class.
            _rename_self_attr(node, public_attr, new_attr)
            log.append(
                f"Renamed public wrappee 'self.{public_attr}' to 'self.{new_attr}' "
                f"in class {node.name!r} at line {node.lineno}"
            )
            changed = True

        if not changed:
            return RefactoringResult(source=source, changed=False, log=log)

        new_source = ast.unparse(tree)
        return RefactoringResult(source=new_source, changed=True, log=log)


def _find_public_wrappee(cls: ast.ClassDef) -> str | None:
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
            if not (isinstance(stmt.value, ast.Name) and stmt.value.id in arg_names):
                continue
            if target.attr in _PUBLIC_WRAPPEE_NAMES and not target.attr.startswith("_"):
                return target.attr
    return None


def _rename_self_attr(cls: ast.ClassDef, old: str, new: str) -> None:
    for sub in ast.walk(cls):
        if (
            isinstance(sub, ast.Attribute)
            and sub.attr == old
            and isinstance(sub.value, ast.Name)
            and sub.value.id == "self"
        ):
            sub.attr = new


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


__all__ = ["DecoratorPrivatizeWrappee"]
