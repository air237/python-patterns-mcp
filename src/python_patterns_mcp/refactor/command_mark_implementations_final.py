"""command-mark-implementations-final — add ``@typing.final`` to every
concrete Command subclass.

Idempotent. Python equivalent of Java's ``command-make-implementations-final``.
"""

from __future__ import annotations

import ast

from .base import Refactoring, RefactoringResult


class CommandMarkImplementationsFinal(Refactoring):
    refactoring_id = "command-mark-implementations-final"

    def apply(self, source: str) -> RefactoringResult:
        log: list[str] = []
        tree = ast.parse(source)
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        abstract_commands = {
            cls.name for cls in classes
            if cls.name.endswith("Command") and _has_abstract_method(cls)
        }
        if not abstract_commands:
            return RefactoringResult(source=source, changed=False, log=log)

        concretes = [
            cls for cls in classes
            if not _has_abstract_method(cls)
            and any(_name_of(b) in abstract_commands for b in cls.bases)
        ]
        if not concretes:
            return RefactoringResult(source=source, changed=False, log=log)

        changed = False
        for cls in concretes:
            if _has_final_decorator(cls):
                continue
            cls.decorator_list.insert(0, ast.Name(id="final", ctx=ast.Load()))
            log.append(
                f"Added @final to concrete command {cls.name!r} at line {cls.lineno}"
            )
            changed = True

        if changed and not _imports_final(tree):
            _insert_final_import(tree)
            log.append("Added 'from typing import final' import")

        if not changed:
            return RefactoringResult(source=source, changed=False, log=log)

        new_source = ast.unparse(tree)
        return RefactoringResult(source=new_source, changed=True, log=log)


def _has_abstract_method(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        for deco in stmt.decorator_list:
            if _name_of(deco) == "abstractmethod":
                return True
    return False


def _has_final_decorator(cls: ast.ClassDef) -> bool:
    for deco in cls.decorator_list:
        if _name_of(deco) == "final":
            return True
    return False


def _imports_final(tree: ast.Module) -> bool:
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "typing":
            for alias in stmt.names:
                if alias.name == "final":
                    return True
    return False


def _insert_final_import(tree: ast.Module) -> None:
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "typing":
            if not any(a.name == "final" for a in stmt.names):
                stmt.names.append(ast.alias(name="final"))
            return
    insert_at = 0
    for i, stmt in enumerate(tree.body):
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
            insert_at = i + 1
        elif isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            insert_at = i + 1
        else:
            break
    tree.body.insert(
        insert_at,
        ast.ImportFrom(module="typing", names=[ast.alias(name="final")], level=0),
    )


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _name_of(node.func)
    return None


__all__ = ["CommandMarkImplementationsFinal"]
