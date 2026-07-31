"""singleton-add-get-instance — add a ``get_instance()`` classmethod to a
singleton-shaped class that doesn't have one yet.

Idempotent: a second invocation is a no-op.

The classmethod's body is trivially ``return cls()`` — which relies on
``__new__`` to do the actual caching. That's the whole point: adding
``get_instance()`` is about **readability at call sites**, not about
changing behaviour.
"""

from __future__ import annotations

import ast

from .base import Refactoring, RefactoringResult

_GET_INSTANCE_SRC = (
    "@classmethod\n"
    "def get_instance(cls):\n"
    "    return cls()\n"
)


class SingletonAddGetInstance(Refactoring):
    refactoring_id = "singleton-add-get-instance"

    def apply(self, source: str) -> RefactoringResult:
        log: list[str] = []
        tree = ast.parse(source)
        changed = False

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            if not _has_instance_attr(node):
                continue
            if _find_method(node, "get_instance") is not None:
                continue

            new_fn = ast.parse(_GET_INSTANCE_SRC).body[0]
            # Append at the end of the class body — placement doesn't matter.
            node.body.append(new_fn)
            log.append(
                f"Added get_instance() classmethod to class {node.name!r} "
                f"at line {node.lineno}"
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


__all__ = ["SingletonAddGetInstance"]
