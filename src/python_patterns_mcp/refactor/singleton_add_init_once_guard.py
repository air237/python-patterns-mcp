"""singleton-add-new-guard — add an ``__init__`` guard so the singleton's
initialisation runs only once even though ``__init__`` is invoked on every
class call.

Operates conservatively: only fires when the class already has a
class-level ``_instance`` attribute initialised to ``None`` AND defines an
``__init__`` but no ``_initialized`` guard.

Idempotent: a second invocation is a no-op.
"""

from __future__ import annotations

import ast

from .base import Refactoring, RefactoringResult


class SingletonAddInitOnceGuard(Refactoring):
    refactoring_id = "singleton-add-init-once-guard"

    def apply(self, source: str) -> RefactoringResult:
        log: list[str] = []
        tree = ast.parse(source)
        changed = False

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            if not _has_instance_attr(node):
                continue
            init_fn = _find_method(node, "__init__")
            if init_fn is None:
                continue
            if _has_initialized_guard(init_fn):
                continue

            # Insert at the very top of __init__:
            #   if getattr(self, "_initialized", False):
            #       return
            #   self._initialized = True
            guard_src = (
                'if getattr(self, "_initialized", False):\n'
                '    return\n'
                'self._initialized = True\n'
            )
            guard_nodes = ast.parse(guard_src).body
            init_fn.body = guard_nodes + init_fn.body  # type: ignore[assignment]
            log.append(
                f"Added once-only __init__ guard to class {node.name!r} at line {init_fn.lineno}"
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


def _has_initialized_guard(fn: ast.FunctionDef) -> bool:
    for sub in ast.walk(fn):
        if isinstance(sub, ast.Attribute) and sub.attr == "_initialized":
            return True
    return False


__all__ = ["SingletonAddInitOnceGuard"]
