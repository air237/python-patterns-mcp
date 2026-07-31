"""singleton-add-threading-lock — add a class-level ``threading.Lock`` and
wrap the ``__new__`` guard with double-checked locking, so concurrent
callers on multiple threads still get exactly one instance.

Only fires when the class already has ``__new__`` with an ``if
cls._instance is None`` check but no ``with`` statement around it.
Idempotent.
"""

from __future__ import annotations

import ast

from .base import Refactoring, RefactoringResult


class SingletonAddThreadingLock(Refactoring):
    refactoring_id = "singleton-add-threading-lock"

    def apply(self, source: str) -> RefactoringResult:
        log: list[str] = []
        tree = ast.parse(source)
        changed = False

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            if not _has_instance_attr(node):
                continue
            new_fn = _find_method(node, "__new__")
            if new_fn is None:
                continue
            if _uses_lock(new_fn):
                continue

            # Add ``_lock`` class attribute if it doesn't exist.
            if not _has_lock_attribute(node):
                lock_stmt = ast.parse(
                    "_lock: threading.Lock = threading.Lock()"
                ).body[0]
                # Insert AFTER any existing class-level assignments, before
                # any methods.
                insert_at = _first_method_index(node)
                node.body.insert(insert_at, lock_stmt)

            # Rewrite the __new__ body to use double-checked locking.
            _wrap_with_double_checked_lock(new_fn)
            log.append(
                f"Added threading.Lock double-checked locking to "
                f"{node.name!r}.__new__ at line {new_fn.lineno}"
            )
            changed = True

        if changed and not _imports_threading(tree):
            _insert_threading_import(tree)
            log.append("Added 'import threading' import")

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


def _has_lock_attribute(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if isinstance(target, ast.Name) and "lock" in target.id.lower():
                    return True
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            if "lock" in stmt.target.id.lower():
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


def _uses_lock(fn: ast.FunctionDef) -> bool:
    for sub in ast.walk(fn):
        if isinstance(sub, ast.With):
            for item in sub.items:
                ctx = item.context_expr
                if isinstance(ctx, ast.Attribute) and "lock" in ctx.attr.lower():
                    return True
                if isinstance(ctx, ast.Name) and "lock" in ctx.id.lower():
                    return True
    return False


def _wrap_with_double_checked_lock(fn: ast.FunctionDef) -> None:
    """Replace the existing ``if cls._instance is None: ...`` body with the
    double-checked-locking equivalent."""
    # Very targeted: only rewrite an ``if cls._instance is None`` at the top.
    for stmt in fn.body:
        if not isinstance(stmt, ast.If):
            continue
        if not _is_instance_none_check(stmt.test):
            continue

        # Rebuild the double-checked-locking body via source-round-trip.
        # ast.unparse-ing hand-built nodes has line-number requirements
        # that ``ast.parse`` fills in automatically — safer path.
        replacement_src = (
            "with cls._lock:\n"
            "    if cls._instance is None:\n"
            "        pass\n"  # placeholder; we swap the body in below
        )
        with_node = ast.parse(replacement_src).body[0]
        assert isinstance(with_node, ast.With)
        inner_if = with_node.body[0]
        assert isinstance(inner_if, ast.If)
        # Reuse the original stmt.body (the meaningful work) as the inner-if body.
        inner_if.body = list(stmt.body)
        # And the outer if now runs the With unconditionally when the fast
        # check succeeds.
        stmt.body = [with_node]
        break


def _is_instance_none_check(test: ast.expr) -> bool:
    """Return True iff ``test`` is ``cls._instance is None`` (or similar)."""
    if not isinstance(test, ast.Compare):
        return False
    if not (len(test.ops) == 1 and isinstance(test.ops[0], ast.Is)):
        return False
    left = test.left
    right = test.comparators[0]
    if not (
        isinstance(left, ast.Attribute)
        and left.attr == "_instance"
        and isinstance(left.value, ast.Name)
        and left.value.id == "cls"
    ):
        return False
    if not (isinstance(right, ast.Constant) and right.value is None):
        return False
    return True


def _imports_threading(tree: ast.Module) -> bool:
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                if alias.name == "threading":
                    return True
    return False


def _insert_threading_import(tree: ast.Module) -> None:
    insert_at = 0
    for i, stmt in enumerate(tree.body):
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
            insert_at = i + 1
        elif isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            insert_at = i + 1
        else:
            break
    tree.body.insert(insert_at, ast.Import(names=[ast.alias(name="threading")]))


__all__ = ["SingletonAddThreadingLock"]
