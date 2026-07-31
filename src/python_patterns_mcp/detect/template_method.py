"""Detect Template Method implementations.

Signals:

* class has ≥1 concrete method whose body calls ≥2 of its own
  ``@abstractmethod`` methods on ``self`` — that concrete method is the
  template
* the class inherits from ``ABC`` (or has a metaclass ``ABCMeta``)
* at least one concrete subclass in the same source overrides the
  abstract hook methods

The detector flags the abstract class (the pattern participant that owns
the template).
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector


class TemplateMethodDetector(PatternDetector):
    pattern = Pattern.TEMPLATE_METHOD

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        hits: list[DetectedPattern] = []
        for cls in classes:
            abstract_hooks = _abstract_method_names(cls)
            if not abstract_hooks:
                continue

            # Find the "template method": a concrete method that calls at
            # least two of the class's own abstract methods.
            templates = _find_template_methods(cls, abstract_hooks)
            if not templates:
                continue

            # Count concrete subclasses.
            concretes = [
                c for c in classes
                if c is not cls
                and any(_name_of(b) == cls.name for b in c.bases)
                and _overrides_any(c, abstract_hooks)
            ]

            signals = [
                f"template method(s) {sorted(templates)} orchestrate "
                f"{len(abstract_hooks)} abstract hook(s)",
                f"{len(concretes)} concrete subclass(es) override the hooks",
            ]
            if _inherits_abc(cls):
                signals.append("inherits from ABC")

            confidence = 0.5 + 0.1 * min(len(concretes), 3)
            if _inherits_abc(cls):
                confidence += 0.1
            if not concretes:
                confidence -= 0.15
            confidence = max(0.1, min(0.95, confidence))

            if concretes:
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
    """Return the names of concrete methods on ``cls`` whose body calls at
    least two of the hooks on ``self``."""
    templates: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in hooks or stmt.name.startswith("__"):
            continue
        # Skip decorated-abstract methods.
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


def _overrides_any(cls: ast.ClassDef, names: set[str]) -> bool:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name in names:
            return True
    return False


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


__all__ = ["TemplateMethodDetector"]
