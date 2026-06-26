"""Detect Singleton implementations.

Recognised signals (each adds confidence):

* class has a class-level attribute named ``_instance`` (or ``_INSTANCE`` /
  ``__instance``) initialised to ``None``
* class overrides ``__new__`` and returns the cached attribute
* class exposes a ``get_instance`` classmethod or staticmethod
* class uses a metaclass whose name contains ``Singleton`` / ``SingletonMeta``
* class inherits from a base whose name is ``Singleton`` or contains ``Borg``
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_INSTANCE_NAMES = {"_instance", "_INSTANCE", "__instance", "_singleton", "_instances"}


class SingletonDetector(PatternDetector):
    pattern = Pattern.SINGLETON

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        hits: list[DetectedPattern] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            signals = self._analyse(node)
            if not signals:
                continue
            # Confidence: 0.4 base + 0.2 per signal, capped at 0.95.
            confidence = min(0.95, 0.4 + 0.2 * len(signals))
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
        signals: list[str] = []

        # ── (1) class-level _instance = None ───────────────────────────
        for stmt in cls.body:
            if isinstance(stmt, ast.Assign):
                for target in stmt.targets:
                    if isinstance(target, ast.Name) and target.id in _INSTANCE_NAMES:
                        if isinstance(stmt.value, ast.Constant) and stmt.value.value is None:
                            signals.append(f"class attribute {target.id!r} initialised to None")
            elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                if stmt.target.id in _INSTANCE_NAMES:
                    if stmt.value is None or (
                        isinstance(stmt.value, ast.Constant) and stmt.value.value is None
                    ):
                        signals.append(f"class attribute {stmt.target.id!r} typed/declared (None)")

        # ── (2) __new__ override that returns the cached instance ──────
        for stmt in cls.body:
            if isinstance(stmt, ast.FunctionDef) and stmt.name == "__new__":
                if self._returns_cached_instance(stmt):
                    signals.append("__new__ returns cached instance")
                else:
                    signals.append("__new__ override present")
                break

        # ── (3) get_instance class/staticmethod ────────────────────────
        for stmt in cls.body:
            if isinstance(stmt, ast.FunctionDef) and stmt.name == "get_instance":
                signals.append("get_instance() factory method")
                break

        # ── (4) Singleton metaclass / base class ───────────────────────
        for kw in cls.keywords:
            if kw.arg == "metaclass":
                meta_name = _name_of(kw.value)
                if meta_name and "singleton" in meta_name.lower():
                    signals.append(f"metaclass={meta_name}")

        for base in cls.bases:
            base_name = _name_of(base)
            if base_name and ("singleton" in base_name.lower() or "borg" in base_name.lower()):
                signals.append(f"inherits from {base_name}")

        return signals

    @staticmethod
    def _returns_cached_instance(fn: ast.FunctionDef) -> bool:
        for sub in ast.walk(fn):
            if isinstance(sub, ast.Return) and isinstance(sub.value, ast.Attribute):
                if sub.value.attr in _INSTANCE_NAMES:
                    return True
        return False


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


__all__ = ["SingletonDetector"]
