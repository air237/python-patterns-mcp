"""Common types for pattern detection."""

from __future__ import annotations

import ast
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from ..catalog import Pattern


@dataclass(slots=True)
class DetectedPattern:
    """A single detection hit."""

    pattern: Pattern
    location: str  # qualified name of the class/function, e.g. "Counter"
    file: str
    line: int
    confidence: float  # 0..1
    signals: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "pattern": self.pattern.name,
            "display_name": self.pattern.display_name,
            "location": self.location,
            "file": self.file,
            "line": self.line,
            "confidence": round(self.confidence, 3),
            "signals": list(self.signals),
        }


class PatternDetector(ABC):
    """Base class for a single-pattern detector."""

    pattern: Pattern  # set by subclasses

    @abstractmethod
    def detect(self, tree: ast.Module, *, origin: str) -> list[DetectedPattern]:
        """Walk the AST and return zero or more hits."""


__all__ = ["DetectedPattern", "PatternDetector"]
