"""composite-privatize-children — rename a Composite's public children
collection attribute to a single-underscore-prefixed name.

Idempotent. Python equivalent of Java's ``composite-make-children-final``.
"""

from __future__ import annotations

import ast

from .base import Refactoring, RefactoringResult

_PUBLIC_CHILDREN_NAMES = {"children", "items", "nodes", "elements"}


class CompositePrivatizeChildren(Refactoring):
    refactoring_id = "composite-privatize-children"

    def apply(self, source: str) -> RefactoringResult:
        log: list[str] = []
        tree = ast.parse(source)
        changed = False

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            public_attr = _find_public_children(node)
            if public_attr is None:
                continue

            new_attr = f"_{public_attr}"
            _rename_self_attr(node, public_attr, new_attr)
            log.append(
                f"Renamed public children collection 'self.{public_attr}' to "
                f"'self.{new_attr}' in class {node.name!r} at line {node.lineno}"
            )
            changed = True

        if not changed:
            return RefactoringResult(source=source, changed=False, log=log)

        new_source = ast.unparse(tree)
        return RefactoringResult(source=new_source, changed=True, log=log)


def _find_public_children(cls: ast.ClassDef) -> str | None:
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
                if (
                    target.attr in _PUBLIC_CHILDREN_NAMES
                    and not target.attr.startswith("_")
                ):
                    return target.attr
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Attribute):
            t = stmt.target
            if (
                isinstance(t.value, ast.Name)
                and t.value.id == "self"
                and t.attr in _PUBLIC_CHILDREN_NAMES
                and not t.attr.startswith("_")
            ):
                return t.attr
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


__all__ = ["CompositePrivatizeChildren"]
