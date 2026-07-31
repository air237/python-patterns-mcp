"""template-method-mark-final — add ``@typing.final`` to the template
method of a Template-Method-shaped class.

Idempotent. Python equivalent of Java's ``template-method-make-final``.
"""

from __future__ import annotations

import ast

from .base import Refactoring, RefactoringResult


class TemplateMethodMarkFinal(Refactoring):
    refactoring_id = "template-method-mark-final"

    def apply(self, source: str) -> RefactoringResult:
        log: list[str] = []
        tree = ast.parse(source)
        changed = False

        for cls in ast.walk(tree):
            if not isinstance(cls, ast.ClassDef):
                continue
            hooks = _abstract_method_names(cls)
            if not hooks:
                continue
            templates = _find_template_methods(cls, hooks)
            if not templates:
                continue

            for template_name in templates:
                fn = _find_method(cls, template_name)
                if fn is None:
                    continue
                if _has_final_decorator(fn):
                    continue
                fn.decorator_list.insert(0, ast.Name(id="final", ctx=ast.Load()))
                log.append(
                    f"Added @final to template method "
                    f"{cls.name!r}.{template_name!r} at line {fn.lineno}"
                )
                changed = True

        if changed and not _imports_final(tree):
            _insert_final_import(tree)
            log.append("Added 'from typing import final' import")

        if not changed:
            return RefactoringResult(source=source, changed=False, log=log)

        new_source = ast.unparse(tree)
        return RefactoringResult(source=new_source, changed=True, log=log)


def _abstract_method_names(cls: ast.ClassDef) -> set[str]:
    names: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        for deco in stmt.decorator_list:
            if _name_of(deco) == "abstractmethod":
                names.add(stmt.name)
                break
    return names


def _find_template_methods(cls: ast.ClassDef, hooks: set[str]) -> set[str]:
    templates: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in hooks or stmt.name.startswith("__"):
            continue
        if any(_name_of(d) == "abstractmethod" for d in stmt.decorator_list):
            continue
        called_hooks: set[str] = set()
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and isinstance(sub.func.value, ast.Name)
                and sub.func.value.id == "self"
                and sub.func.attr in hooks
            ):
                called_hooks.add(sub.func.attr)
        if len(called_hooks) >= 2:
            templates.add(stmt.name)
    return templates


def _has_final_decorator(fn: ast.FunctionDef) -> bool:
    for deco in fn.decorator_list:
        if _name_of(deco) == "final":
            return True
    return False


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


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


__all__ = ["TemplateMethodMarkFinal"]
