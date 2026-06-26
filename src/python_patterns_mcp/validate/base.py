"""Common types for pattern validation."""

from __future__ import annotations

import ast
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from ..catalog import Pattern


class Severity(Enum):
    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


@dataclass(slots=True)
class ValidationIssue:
    pattern: Pattern
    location: str
    line: int
    severity: Severity
    message: str
    suggestion: str

    def to_dict(self) -> dict:
        return {
            "pattern": self.pattern.name,
            "location": self.location,
            "line": self.line,
            "severity": self.severity.value,
            "message": self.message,
            "suggestion": self.suggestion,
        }


class PatternValidator(ABC):
    pattern: Pattern

    @abstractmethod
    def validate(self, tree: ast.Module) -> list[ValidationIssue]: ...


__all__ = ["Severity", "ValidationIssue", "PatternValidator"]
