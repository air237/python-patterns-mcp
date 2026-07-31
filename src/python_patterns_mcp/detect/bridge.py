"""Detect Bridge implementations.

Bridge and Decorator/Proxy all use composition — the distinguishing feature
of Bridge is that the *abstraction* and the *implementation* are separate
class hierarchies, and the abstraction inherits from an abstraction-family
base (not from the implementation).

Signals:

* class stores a member typed to some abstract base (implementation interface)
* the stored member's type does NOT appear in the class's own MRO — the
  abstraction and implementation are *separate* hierarchies
* the class has at least one method that delegates to the stored implementor
* concrete implementations exist for the implementor interface (or at
  least the interface is abstract)
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_IMPLEMENTOR_NAMES = {
    "_implementor",
    "_impl",
    "_implementation",
    "_backend",
    "_device",
    "_platform",
    "_engine",
}


class BridgeDetector(PatternDetector):
    pattern = Pattern.BRIDGE

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        # Look for abstract implementation bases (ABCs).
        abstract_impls = {
            cls.name for cls in classes
            if _has_abstract_method(cls)
        }
        if not abstract_impls:
            return []

        hits: list[DetectedPattern] = []
        for cls in classes:
            if _has_abstract_method(cls):
                continue  # abstract implementations themselves aren't Bridges

            impl_attr, impl_type = _find_implementor_attribute(cls)
            if impl_attr is None or impl_type is None:
                continue
            if impl_type not in abstract_impls:
                continue

            # Check that the implementor type is NOT in the class's own MRO.
            # (Prevents flagging a class that inherits from the impl.)
            if _inherits(cls, impl_type):
                continue

            # Check that at least one method delegates to the implementor.
            forwarding = _forwarding_methods(cls, impl_attr)
            if not forwarding:
                continue

            signals = [
                f"stores implementor as {impl_attr!r} typed {impl_type!r}",
                f"{impl_type!r} is an abstract base with abstract methods",
                f"{len(forwarding)} method(s) delegate to the implementor: "
                + ", ".join(sorted(forwarding)),
                "abstraction and implementation are separate hierarchies",
            ]
            confidence = 0.6 + 0.1 * min(len(forwarding), 3)
            confidence = min(0.95, confidence)
            hits.append(
                DetectedPattern(
                    pattern=self.pattern,
                    location=cls.name,
                    file=origin,
                    line=cls.lineno,
                    confidence=confidence,
                    signals=signals,
                )
            )
        return hits


def _has_abstract_method(cls: ast.ClassDef) -> bool:
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        for deco in stmt.decorator_list:
            if _name_of(deco) == "abstractmethod":
                return True
    return False


def _find_implementor_attribute(cls: ast.ClassDef) -> tuple[str | None, str | None]:
    """Look at ``__init__`` for an assignment ``self._impl = arg`` where
    ``arg`` has a type annotation."""
    init = _find_method(cls, "__init__")
    if init is None:
        return None, None
    arg_types: dict[str, str] = {}
    for arg in init.args.args[1:]:
        if arg.annotation is not None:
            t = _name_of(arg.annotation)
            if t is not None:
                arg_types[arg.arg] = t
    for stmt in ast.walk(init):
        if not isinstance(stmt, ast.Assign):
            continue
        for target in stmt.targets:
            if not (isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"):
                continue
            if target.attr not in _IMPLEMENTOR_NAMES:
                continue
            if isinstance(stmt.value, ast.Name) and stmt.value.id in arg_types:
                return target.attr, arg_types[stmt.value.id]
    return None, None


def _forwarding_methods(cls: ast.ClassDef, impl_attr: str) -> set[str]:
    result: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Attribute)
                and sub.attr == impl_attr
                and isinstance(sub.value, ast.Name)
                and sub.value.id == "self"
            ):
                result.add(stmt.name)
                break
    return result


def _inherits(cls: ast.ClassDef, name: str) -> bool:
    for base in cls.bases:
        if _name_of(base) == name:
            return True
    return False


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _name_of(node.func)
    if isinstance(node, ast.Subscript):
        return _name_of(node.value)
    return None


__all__ = ["BridgeDetector"]
