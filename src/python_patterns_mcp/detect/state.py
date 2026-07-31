"""Detect State implementations.

Signals:

* one class holds a ``_state`` attribute typed to an abstract State
* concrete State subclasses (name ends with ``State``) inherit from the
  same abstract base and override the same methods
* at least one concrete state re-assigns ``ctx._state = OtherState()`` —
  the state-transition idiom that separates State from Strategy.

The detector flags the abstract State base class (the pattern participant
of interest — the Context is trivially derivable from it).
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector


class StateDetector(PatternDetector):
    pattern = Pattern.STATE

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

        # Find abstract State bases: name ends with "State" AND has ≥1 abstract method.
        abstract_states: dict[str, ast.ClassDef] = {}
        for cls in classes:
            if not cls.name.endswith("State"):
                continue
            if not _has_abstract_method(cls):
                continue
            abstract_states[cls.name] = cls

        if not abstract_states:
            return []

        hits: list[DetectedPattern] = []
        for name, cls in abstract_states.items():
            # Concrete state subclasses in this module.
            concretes = [
                c for c in classes
                if c is not cls
                and any(_name_of(b) == name for b in c.bases)
            ]

            # Does at least one concrete state re-assign ``<something>._state``?
            transitions = _count_state_transitions(concretes)

            signals = [
                f"{len(concretes)} concrete state subclass(es) inheriting {name!r}",
            ]
            if transitions > 0:
                signals.append(
                    f"{transitions} state transition(s) detected "
                    f"(assignments to '._state' inside state subclasses)"
                )

            confidence = 0.4 + 0.1 * min(len(concretes), 3)
            if transitions >= 1:
                confidence += 0.2  # this is what distinguishes State from Strategy
            if len(concretes) < 2:
                confidence -= 0.15
            confidence = max(0.1, min(0.95, confidence))

            # Only emit if we have concrete states AND at least one transition —
            # otherwise it's Strategy or a plain ABC.
            if concretes and transitions >= 1:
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
            n = _name_of(deco)
            if n == "abstractmethod":
                return True
    return False


def _count_state_transitions(classes: list[ast.ClassDef]) -> int:
    """Count assignments of the form ``<something>._state = X()`` in the
    bodies of the given classes."""
    count = 0
    for cls in classes:
        for stmt in ast.walk(cls):
            if not isinstance(stmt, ast.Assign):
                continue
            for target in stmt.targets:
                if (
                    isinstance(target, ast.Attribute)
                    and target.attr == "_state"
                ):
                    count += 1
    return count


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _name_of(node.func)
    return None


__all__ = ["StateDetector"]
