"""factory-method-make-creator-abstract — ensure an abstract creator that
has an ``@abstractmethod``-decorated factory method also inherits from
``abc.ABC``.

Without ``ABC`` inheritance, forgetting to override the factory method in
a concrete creator silently produces a working (but broken) instance; with
``ABC`` inheritance, instantiation fails fast with ``TypeError: Can't
instantiate abstract class``.

Idempotent: a second invocation is a no-op.
"""

from __future__ import annotations

import ast

from .base import Refactoring, RefactoringResult

_FACTORY_PREFIXES = ("create_", "make_", "build_")
_FACTORY_EXACT = {"factory", "create", "make", "build"}


class FactoryMethodMakeCreatorAbstract(Refactoring):
    refactoring_id = "factory-method-make-creator-abstract"

    def apply(self, source: str) -> RefactoringResult:
        log: list[str] = []
        tree = ast.parse(source)
        changed = False

        # Make sure ``from abc import ABC`` (and abstractmethod) is present
        # once we start emitting ``ABC`` bases.
        need_abc_import = False

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            if not _has_abstract_factory_method(node):
                continue
            if _inherits_abc(node):
                continue  # already correct — idempotent

            node.bases.append(ast.Name(id="ABC", ctx=ast.Load()))
            log.append(
                f"Added ABC base to abstract creator {node.name!r} at line {node.lineno}"
            )
            changed = True
            need_abc_import = True

        if changed and need_abc_import and not _imports_abc(tree):
            _insert_abc_import(tree)
            log.append("Added 'from abc import ABC' import")

        if not changed:
            return RefactoringResult(source=source, changed=False, log=log)

        new_source = ast.unparse(tree)
        return RefactoringResult(source=new_source, changed=True, log=log)


def _has_abstract_factory_method(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if not _is_abstract(stmt):
            continue
        if _looks_like_factory(stmt.name):
            return True
    return False


def _is_abstract(fn: ast.FunctionDef) -> bool:
    for deco in fn.decorator_list:
        n = _name_of(deco)
        if n == "abstractmethod":
            return True
    return False


def _looks_like_factory(name: str) -> bool:
    if name in _FACTORY_EXACT:
        return True
    return any(name.startswith(p) for p in _FACTORY_PREFIXES)


def _inherits_abc(cls: ast.ClassDef) -> bool:
    for base in cls.bases:
        n = _name_of(base)
        if n in {"ABC", "ABCMeta"}:
            return True
    for kw in cls.keywords:
        if kw.arg == "metaclass" and _name_of(kw.value) == "ABCMeta":
            return True
    return False


def _imports_abc(tree: ast.Module) -> bool:
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "abc":
            for alias in stmt.names:
                if alias.name == "ABC":
                    return True
    return False


def _insert_abc_import(tree: ast.Module) -> None:
    # Extend an existing ``from abc import ...`` line if there is one; else
    # prepend a new one.
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "abc":
            if not any(a.name == "ABC" for a in stmt.names):
                stmt.names.append(ast.alias(name="ABC"))
            return
    # No abc import yet — insert one at the top (after docstring & __future__).
    insert_at = 0
    for i, stmt in enumerate(tree.body):
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
            insert_at = i + 1
        elif isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            insert_at = i + 1
        else:
            break
    tree.body.insert(insert_at, ast.ImportFrom(module="abc", names=[ast.alias(name="ABC")], level=0))


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _name_of(node.func)
    return None


__all__ = ["FactoryMethodMakeCreatorAbstract"]
