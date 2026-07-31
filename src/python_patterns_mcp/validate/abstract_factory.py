"""Abstract Factory validator — flags common Abstract Factory pitfalls."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, Severity, ValidationIssue

_FACTORY_PREFIXES = ("create_", "make_", "build_")


class AbstractFactoryValidator(PatternValidator):
    pattern = Pattern.ABSTRACT_FACTORY

    def validate(self, tree: ast.Module) -> list[ValidationIssue]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        abstract_factories: dict[str, tuple[ast.ClassDef, set[str]]] = {}
        for cls in classes:
            factory_methods = _abstract_factory_methods(cls)
            if len(factory_methods) >= 2:
                abstract_factories[cls.name] = (cls, factory_methods)

        issues: list[ValidationIssue] = []
        for name, (cls, factory_methods) in abstract_factories.items():
            # ── INFO: no ABC inheritance ─────────────────────────────
            if not _inherits_abc(cls):
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.INFO,
                        message=(
                            f"Abstract factory {cls.name!r} does not inherit "
                            f"from abc.ABC. Missing overrides in concrete "
                            f"factories will fail only on first call, not on "
                            f"instantiation."
                        ),
                        suggestion=(
                            "Inherit from abc.ABC so instantiating a concrete "
                            "factory that forgot to override a factory method "
                            "fails immediately."
                        ),
                    )
                )

            # Find concrete subclasses.
            concretes = [
                c for c in classes
                if c is not cls
                and any(_name_of(b) == name for b in c.bases)
            ]

            # ── WARNING: concrete factory misses some methods ────────
            for c in concretes:
                sub_methods = {
                    m.name for m in c.body if isinstance(m, ast.FunctionDef)
                }
                missing = factory_methods - sub_methods
                if missing:
                    issues.append(
                        ValidationIssue(
                            pattern=self.pattern,
                            location=c.name,
                            line=c.lineno,
                            severity=Severity.WARNING,
                            message=(
                                f"Concrete factory {c.name!r} does not "
                                f"override {sorted(missing)!r}. Client code "
                                f"that calls the missing method(s) will fail "
                                f"at runtime with a TypeError."
                            ),
                            suggestion=(
                                f"Implement {sorted(missing)!r} on "
                                f"{c.name!r}. If the family really doesn't "
                                "need those products, remove them from the "
                                "abstract factory instead."
                            ),
                        )
                    )

            # ── WARNING: no concrete factories at all ────────────────
            if not concretes:
                issues.append(
                    ValidationIssue(
                        pattern=self.pattern,
                        location=cls.name,
                        line=cls.lineno,
                        severity=Severity.WARNING,
                        message=(
                            f"Abstract factory {cls.name!r} has no concrete "
                            f"subclasses in this source. An Abstract Factory "
                            f"with zero families is dead code."
                        ),
                        suggestion=(
                            "Add at least one concrete factory implementing "
                            "all abstract factory methods."
                        ),
                    )
                )
        return issues


def _abstract_factory_methods(cls: ast.ClassDef) -> set[str]:
    methods: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        for deco in stmt.decorator_list:
            if _name_of(deco) == "abstractmethod":
                if any(stmt.name.startswith(p) for p in _FACTORY_PREFIXES):
                    methods.add(stmt.name)
                break
    return methods


def _inherits_abc(cls: ast.ClassDef) -> bool:
    for base in cls.bases:
        n = _name_of(base)
        if n in {"ABC", "ABCMeta"}:
            return True
    for kw in cls.keywords:
        if kw.arg == "metaclass" and _name_of(kw.value) == "ABCMeta":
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


__all__ = ["AbstractFactoryValidator"]
