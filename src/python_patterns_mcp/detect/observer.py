"""Detect Observer / EventBus / Pub-Sub implementations.

Signals:

* class has a ``subscribe``/``add_listener``/``register`` method
* class has an ``unsubscribe``/``remove_listener``/``unregister`` method
* class has an ``emit``/``notify``/``publish``/``fire`` method
* (bonus) class stores listeners in a ``list``, ``set``, or ``WeakSet``
"""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import DetectedPattern, PatternDetector

_SUB = {"subscribe", "add_listener", "add_observer", "register", "attach"}
_UNSUB = {"unsubscribe", "remove_listener", "remove_observer", "unregister", "detach"}
_EMIT = {"emit", "notify", "publish", "fire", "broadcast", "dispatch", "notify_all"}


class ObserverDetector(PatternDetector):
    pattern = Pattern.OBSERVER

    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        hits: list[DetectedPattern] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            method_names = {m.name for m in node.body if isinstance(m, ast.FunctionDef)}
            has_sub = bool(_SUB & method_names)
            has_emit = bool(_EMIT & method_names)
            if not (has_sub and has_emit):
                continue

            signals: list[str] = []
            sub_hit = sorted(_SUB & method_names)
            unsub_hit = sorted(_UNSUB & method_names)
            emit_hit = sorted(_EMIT & method_names)
            signals.append(f"subscribe-like methods: {', '.join(sub_hit)}")
            if unsub_hit:
                signals.append(f"unsubscribe-like methods: {', '.join(unsub_hit)}")
            signals.append(f"emit-like methods: {', '.join(emit_hit)}")

            if _uses_weakset(node):
                signals.append("uses weakref.WeakSet for listener storage")

            confidence = 0.5 + 0.1 * len(signals)
            confidence = min(0.95, confidence)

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


def _uses_weakset(cls: ast.ClassDef) -> bool:
    for sub in ast.walk(cls):
        if isinstance(sub, ast.Attribute) and sub.attr == "WeakSet":
            return True
        if isinstance(sub, ast.Name) and sub.id == "WeakSet":
            return True
    return False


__all__ = ["ObserverDetector"]
