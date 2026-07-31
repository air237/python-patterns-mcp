"""Detect Flyweight implementations.

Signals (Flyweight is detected on the *factory* class — that's where the
cache lives):

* class has a private cache attribute (typically ``_cache``,
  ``_flyweights``, ``_pool``) initialised to ``{}``
* class has a ``get``/``get_flyweight``/``create``/``for_key`` method that:
    - looks up ``key`` in the cache and returns it if present,
    - otherwise creates a new object, stores it, and returns it.
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_CACHE_NAMES = {"_cache", "_flyweights", "_pool", "_instances", "_registry", "_lookup"}
_ACCESSOR_NAMES = {"get", "get_flyweight", "create", "for_key", "obtain", "lookup"}


class FlyweightDetector(PatternDetector):
    pattern = Pattern.FLYWEIGHT

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        hits: list[DetectedPattern] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            signals = self._analyse(node)
            if not signals:
                continue
            confidence = min(0.95, 0.5 + 0.15 * len(signals))
            hits.append(
                DetectedPattern(
                    pattern=self.pattern,
                    location=node.name,
                    file=origin,
                    line=node.lineno,
                    confidence=confidence,
                    signals=signals,
                )
            )
        return hits

    def _analyse(self, cls: ast.ClassDef) -> list[str]:
        cache_attr = _find_cache_attribute(cls)
        if cache_attr is None:
            return []

        # Look for an accessor method that reads *and* writes the cache
        # (the "get or create" idiom).
        accessor = _find_cache_accessor(cls, cache_attr)
        if accessor is None:
            return []

        return [
            f"stores flyweight cache as {cache_attr!r}",
            f"method {accessor!r} implements get-or-create against the cache",
        ]


def _find_cache_attribute(cls: ast.ClassDef) -> str | None:
    """Return an attribute name assigned ``{}`` in __init__ (or annotated
    with a dict/mapping type) matching one of the canonical cache names."""
    init = _find_method(cls, "__init__")
    if init is None:
        return None
    for stmt in ast.walk(init):
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if not (isinstance(target, ast.Attribute)
                        and isinstance(target.value, ast.Name)
                        and target.value.id == "self"):
                    continue
                if target.attr not in _CACHE_NAMES:
                    continue
                if isinstance(stmt.value, ast.Dict):
                    return target.attr
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Attribute):
            t = stmt.target
            if (
                isinstance(t.value, ast.Name)
                and t.value.id == "self"
                and t.attr in _CACHE_NAMES
            ):
                # Any annotated value is fine here — dict/{} would already
                # have been picked up by the Assign branch.
                return t.attr
    return None


def _find_cache_accessor(cls: ast.ClassDef, cache_attr: str) -> str | None:
    """Return the name of a method that both READS and WRITES ``self.<cache_attr>``."""
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        # Bonus for known accessor names — still require read+write.
        reads_cache = False
        writes_cache = False
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Attribute)
                and sub.attr == cache_attr
                and isinstance(sub.value, ast.Name)
                and sub.value.id == "self"
            ):
                reads_cache = True
            if isinstance(sub, ast.Subscript):
                inner = sub.value
                if (
                    isinstance(inner, ast.Attribute)
                    and inner.attr == cache_attr
                    and isinstance(inner.value, ast.Name)
                    and inner.value.id == "self"
                ):
                    # ``self._cache[key] = value`` is captured by the Assign
                    # scan below; but subscript reads count too.
                    reads_cache = True
            if isinstance(sub, ast.Assign):
                for target in sub.targets:
                    if isinstance(target, ast.Subscript):
                        inner = target.value
                        if (
                            isinstance(inner, ast.Attribute)
                            and inner.attr == cache_attr
                            and isinstance(inner.value, ast.Name)
                            and inner.value.id == "self"
                        ):
                            writes_cache = True
        if reads_cache and writes_cache:
            return stmt.name
        if reads_cache and stmt.name in _ACCESSOR_NAMES:
            # An accessor whose write happens through ``.setdefault(...)``
            # etc. — still Flyweight-shaped.
            return stmt.name
    return None


def _find_method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    for stmt in cls.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
            return stmt
    return None


__all__ = ["FlyweightDetector"]
