"""singleton-add-new-guard — add a ``__new__`` override that caches and
returns the single instance, if the class is structurally a singleton (has
a class-level ``_instance = None`` attribute) but is missing the ``__new__``
override.

Idempotent: a second invocation is a no-op.
"""

from __future__ import annotations

import ast

from .base import Refactoring, RefactoringResult

_NEW_SRC = (
    "def __new__(cls, *args, **kwargs):\n"
    "    if cls._instance is None:\n"
    "        cls._instance = super().__new__(cls)\n"
    "    return cls._instance\n"
)


class SingletonAddNewGuard(Refactoring):
    refactoring_id = "singleton-add-new-guard"

    def apply(self, source: str) -> RefactoringResult:
        log: list[str] = []
        tree = ast.parse(source)
        changed = False

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            if not _has_instance_attr(node):
                continue
            if _find_method(node, "__new__") is not None:
                continue  # already there — idempotent

            new_fn = ast.parse(_NEW_SRC).body[0]
            # Insert __new__ right after class-level assignments, before any
            # other methods so the file reads top-down.
            insert_at = _first_method_index(node)
            node.body.insert(insert_at, new_fn)
            log.append(
                f"Added __new__ singleton guard to class {node.name!r} at line {node.lineno}"
            )
            changed = True

        if not changed:
            return RefactoringResult(source=source, changed=False, log=log)
        new_source = ast.unparse(tree)
        return RefactoringResult(source=new_source, changed=True, log=log)


def _has_instance_attr(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if isinstance(target, ast.Name) and target.id == "_instance":
                    if isinstance(stmt.value, ast.Constant) and stmt.value.value is None:
                        return True
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            if stmt.target.id == "_instance":
                return True
    return False


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


def _first_method_index(cls: ast.ClassDef) -> int:
    for i, stmt in enumerate(cls.body):
        if isinstance(stmt, ast.FunctionDef):
            return i
    return len(cls.body)


__all__ = ["SingletonAddNewGuard"]
