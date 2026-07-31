"""Factory Method validator — flags common Factory Method pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue

_FACTORY_PREFIXES = ("create_", "make_", "build_")
_FACTORY_EXACT = {"factory", "create", "make", "build"}


class FactoryMethodValidator(PatternValidator):
    pattern = Pattern.FACTORY_METHOD

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        # Locate abstract creators (any class with @abstractmethod that looks
        # like a factory method).
        creators: dict[str, tuple[ast.ClassDef, set[str]]] = {}
        for cls in classes:
            factory_methods = _abstract_factory_methods(cls)
            if factory_methods:
                creators[cls.name] = (cls, factory_methods)

        issues: list[ValidationIssue] = []
        for name, (cls, factory_methods) in creators.items():
            # ── INFO: creator doesn't inherit ABC — override chain silently
            # broken if concrete creator forgets to override.
            if not _inherits_abc(cls):
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.INFO,
                        message=(
                            f"Abstract creator {cls.name!r} does not inherit "
                            f"from abc.ABC. Missing overrides in concrete "
                            f"creators will only fail when the factory method "
                            f"is called, not at instantiation."
                        ),
                        suggestion=(
                            "Inherit from abc.ABC so that instantiating a "
                            "concrete creator without overriding the factory "
                            "method fails immediately."
                        ),
                    )
                )

            # ── WARNING: no concrete subclasses in this source ─────────────
            concrete_subclasses = [
                c for c in classes
                if c is not cls
                and any(
                    _name_of(b) == name for b in c.bases
                )
                and _overrides_any(c, factory_methods)
            ]
            if not concrete_subclasses:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Abstract creator {cls.name!r} has no concrete "
                            f"subclass overriding {sorted(factory_methods)!r} "
                            f"in this source. A Factory Method with zero "
                            f"concrete creators is dead code."
                        ),
                        suggestion=(
                            "Add at least one concrete creator subclass that "
                            "overrides the factory method with a concrete "
                            "product."
                        ),
                    )
                )

            # ── INFO: factory method returns bare ``object``/no annotation ──
            for stmt in cls.body:
                if not isinstance(stmt, ast.FunctionDef):
                    continue
                if stmt.name not in factory_methods:
                    continue
                if stmt.returns is None:
                    issues.append(
                        ValidationIssue(
                            pattern=self.pattern,
                            location=f"{cls.name}.{stmt.name}",
                            line=stmt.lineno,
                            severity=Severity.INFO,
                            message=(
                                f"Factory method {stmt.name!r} has no return "
                                f"type annotation. Callers cannot reason "
                                f"about the product type without one."
                            ),
                            suggestion=(
                                "Annotate the factory method with the abstract "
                                "product type (e.g. ``-> Button``) so type "
                                "checkers can verify concrete creators."
                            ),
                        )
                    )

        return issues


def _abstract_factory_methods(cls: ast.ClassDef) -> set[str]:
    methods: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if not _is_abstract(stmt):
            continue
        if _looks_like_factory(stmt.name):
            methods.add(stmt.name)
    return methods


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


def _overrides_any(cls: ast.ClassDef, method_names: set[str]) -> bool:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name in method_names:
            # And it's not still abstract in the subclass.
            if not _is_abstract(stmt):
                return True
    return False


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _name_of(node.func)
    return None


__all__ = ["FactoryMethodValidator"]
