"""Detect Proxy implementations.

Signals:

* class shares a base with a "real" subject class (either same abstract
  base, or the proxy inherits directly from the real subject)
* class stores an ``Optional[...]`` real-subject attribute that starts
  ``None`` (virtual-proxy idiom)
* class has methods that delegate to the real subject
* class name ends with ``Proxy`` (weak-but-common signal)

Signature difference from Decorator: Decorator's wrappee is *always* set at
construction (composition of behaviour); Proxy's real subject is often
constructed lazily (access control).
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_SUBJECT_NAMES = {
    "_subject",
    "_real",
    "_real_subject",
    "_target",
    "_backing",
    "_delegate",
}


class ProxyDetector(PatternDetector):
    pattern = Pattern.PROXY

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        hits: list[DetectedPattern] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            signals = self._analyse(node)
            if not signals:
                continue
            confidence = min(0.95, 0.4 + 0.15 * len(signals))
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

        subject_attr, is_lazy = _find_subject_attribute(cls)
        if subject_attr is None:
            return []

        signals.append(f"stores subject as {subject_attr!r}")
        if is_lazy:
            signals.append(
                "virtual-proxy idiom: subject starts as None and is set on demand"
            )

        # Methods that delegate to the subject attribute.
        forwarding = _forwarding_methods(cls, subject_attr)
        if not forwarding:
            return []  # not a proxy, just composition
        signals.append(
            f"{len(forwarding)} method(s) delegate to {subject_attr!r}: "
            + ", ".join(sorted(forwarding))
        )

        if cls.name.endswith("Proxy"):
            signals.append("name ends with 'Proxy'")

        # Bonus: the class shares a base with a class that looks like a
        # "real" subject (same base ABC).
        if _shares_base_with_real_subject(cls):
            signals.append("shares abstract base with a 'Real*' class")

        return signals


def _find_subject_attribute(cls: ast.ClassDef) -> tuple[str | None, bool]:
    """Return ``(attribute_name, is_lazy)`` for the proxy's subject.

    ``is_lazy`` is True when the attribute is assigned ``None`` in ``__init__``
    (virtual-proxy idiom).
    """
    init = _find_method(cls, "__init__")
    if init is None:
        return None, False
    is_lazy = False
    found: str | None = None
    for stmt in ast.walk(init):
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if not (isinstance(target, ast.Attribute)
                        and isinstance(target.value, ast.Name)
                        and target.value.id == "self"):
                    continue
                if target.attr not in _SUBJECT_NAMES:
                    continue
                found = target.attr
                if (
                    isinstance(stmt.value, ast.Constant)
                    and stmt.value.value is None
                ):
                    is_lazy = True
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Attribute):
            t = stmt.target
            if (
                isinstance(t.value, ast.Name)
                and t.value.id == "self"
                and t.attr in _SUBJECT_NAMES
            ):
                found = t.attr
                if (
                    stmt.value is not None
                    and isinstance(stmt.value, ast.Constant)
                    and stmt.value.value is None
                ):
                    is_lazy = True
    return found, is_lazy


def _forwarding_methods(cls: ast.ClassDef, subject_attr: str) -> set[str]:
    result: set[str] = set()
    for stmt in cls.body:
        if not isinstance(stmt, ast.FunctionDef):
            continue
        if stmt.name in {"__init__", "__new__"}:
            continue
        for sub in ast.walk(stmt):
            if (
                isinstance(sub, ast.Attribute)
                and sub.attr == subject_attr
                and isinstance(sub.value, ast.Name)
                and sub.value.id == "self"
            ):
                result.add(stmt.name)
                break
    return result


def _shares_base_with_real_subject(cls: ast.ClassDef) -> bool:
    """Weak heuristic — the class inherits from a base that also has a
    ``Real<something>`` sibling. We can only check names, not resolve types."""
    base_names = {_name_of(b) for b in cls.bases}
    return any(
        n is not None and (n.startswith("Real") or n.endswith("Subject"))
        for n in base_names
    ) or any(n in {"ABC", "ABCMeta"} for n in base_names)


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


__all__ = ["ProxyDetector"]
