"""observer-snapshot-iteration — wrap the iterated listener collection
inside an emit-like method with ``list(...)`` so a subscriber that
unsubscribes itself during notification doesn't mutate the collection
mid-iteration.

Only fires when the observer class already stores a listener collection
and the emit method iterates it *directly* (i.e., not through a snapshot
call). Idempotent.

Python equivalent of Java's ``observer-snapshot-iteration``.
"""

from __future__ import annotations

import ast

from .base import Refactoring, RefactoringResult

_LISTENER_NAMES = {
    "_listeners",
    "_observers",
    "_subscribers",
    "_subs",
    "_weak",
    "_strong",
    "_handlers",
    "_callbacks",
    "listeners",
    "observers",
    "subscribers",
    "subs",
    "handlers",
    "callbacks",
}
_EMIT_NAMES = {"emit", "notify", "publish", "fire", "broadcast", "dispatch", "notify_all"}
_SAFE_WRAPPERS = {"list", "tuple", "frozenset", "set"}


class ObserverSnapshotIteration(Refactoring):
    refactoring_id = "observer-snapshot-iteration"

    def apply(self, source: str) -> RefactoringResult:
        log: list[str] = []
        tree = ast.parse(source)
        changed = False

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            listener_attrs = _find_listener_attrs(node)
            if not listener_attrs:
                continue

            for stmt in node.body:
                if not isinstance(stmt, ast.FunctionDef):
                    continue
                if stmt.name not in _EMIT_NAMES:
                    continue

                # Walk the emit method and wrap any bare
                # ``self.<listeners>`` used as the ``iter`` of a For loop.
                for sub in ast.walk(stmt):
                    iters_to_wrap: list[ast.expr] = []
                    if isinstance(sub, ast.For):
                        if _is_bare_listener_iter(sub.iter, listener_attrs):
                            iters_to_wrap.append(sub.iter)
                            new_iter = _wrap_in_list(sub.iter)
                            sub.iter = new_iter
                            log.append(
                                f"Wrapped iterated listener collection in "
                                f"{node.name!r}.{stmt.name}() at line "
                                f"{sub.lineno} with list(...)"
                            )
                            changed = True

        if not changed:
            return RefactoringResult(source=source, changed=False, log=log)

        new_source = ast.unparse(tree)
        return RefactoringResult(source=new_source, changed=True, log=log)


def _find_listener_attrs(cls: ast.ClassDef) -> set[str]:
    init = _find_method(cls, "__init__")
    if init is None:
        return set()
    found: set[str] = set()
    for stmt in ast.walk(init):
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if not (isinstance(target, ast.Attribute)
                        and isinstance(target.value, ast.Name)
                        and target.value.id == "self"):
                    continue
                if target.attr in _LISTENER_NAMES:
                    found.add(target.attr)
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Attribute):
            t = stmt.target
            if (
                isinstance(t.value, ast.Name)
                and t.value.id == "self"
                and t.attr in _LISTENER_NAMES
            ):
                found.add(t.attr)
    return found


def _is_bare_listener_iter(node: ast.expr, listener_attrs: set[str]) -> bool:
    """Return True iff ``node`` is exactly ``self.<attr>`` for a known listener
    collection, *not* wrapped in list(...) or similar."""
    if (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "self"
        and node.attr in listener_attrs
    ):
        return True
    return False


def _wrap_in_list(expr: ast.expr) -> ast.expr:
    """Return ``list(<expr>)`` as an AST node."""
    return ast.Call(
        func=ast.Name(id="list", ctx=ast.Load()),
        args=[expr],
        keywords=[],
    )


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


__all__ = ["ObserverSnapshotIteration"]
