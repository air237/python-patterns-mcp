"""Dispatch refactorings by ID."""

from __future__ import annotations

from .base import Refactoring, RefactoringError, RefactoringResult
from .singleton_add_init_once_guard import SingletonAddInitOnceGuard
from .singleton_add_new_guard import SingletonAddNewGuard


class PatternRefactoringEngine:
    _instance: PatternRefactoringEngine | None = None

    def __new__(cls) -> PatternRefactoringEngine:
        if cls._instance is None:
            inst = super().__new__(cls)
            inst._refactorings: dict[str, Refactoring] = {  # type: ignore[attr-defined]
                r.refactoring_id: r for r in (
                    SingletonAddNewGuard(),
                    SingletonAddInitOnceGuard(),
                )
            }
            cls._instance = inst
        return cls._instance

    @classmethod
    def get_instance(cls) -> PatternRefactoringEngine:
        return cls()

    def supported_refactoring_ids(self) -> list[str]:
        return sorted(self._refactorings.keys())  # type: ignore[attr-defined]

    def apply(self, source: str, *, refactoring_id: str) -> RefactoringResult:
        if refactoring_id not in self._refactorings:  # type: ignore[attr-defined]
            raise RefactoringError(
                f"Unknown refactoring: {refactoring_id!r}. Supported: "
                + ", ".join(self.supported_refactoring_ids())
            )
        return self._refactorings[refactoring_id].apply(source)  # type: ignore[attr-defined]


__all__ = ["PatternRefactoringEngine"]
