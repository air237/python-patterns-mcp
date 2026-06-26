"""Common types for refactorings."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


class RefactoringError(ValueError):
    """Raised when a refactoring cannot be applied to the given source."""


@dataclass(slots=True)
class RefactoringResult:
    source: str  # the (possibly rewritten) source
    changed: bool
    log: list[str] = field(default_factory=list)


class Refactoring(ABC):
    """A single, idempotent refactoring identified by ``refactoring_id``."""

    refactoring_id: str

    @abstractmethod
    def apply(self, source: str) -> RefactoringResult: ...


__all__ = ["Refactoring", "RefactoringError", "RefactoringResult"]
