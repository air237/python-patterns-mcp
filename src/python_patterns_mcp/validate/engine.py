"""Wire up the available pattern validators."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .base import PatternValidator, ValidationIssue
from .builder import BuilderValidator
from .singleton import SingletonValidator
from .strategy import StrategyValidator


class PatternValidationEngine:
    """Runs every registered validator against a parsed Python AST."""

    _instance: PatternValidationEngine | None = None

    def __new__(cls) -> PatternValidationEngine:
        if cls._instance is None:
            inst = super().__new__(cls)
            inst._validators: dict[Pattern, PatternValidator] = {  # type: ignore[attr-defined]
                v.pattern: v for v in (
                    SingletonValidator(),
                    BuilderValidator(),
                    StrategyValidator(),
                )
            }
            cls._instance = inst
        return cls._instance

    @classmethod
    def get_instance(cls) -> PatternValidationEngine:
        return cls()

    def supported_patterns(self) -> list[Pattern]:
        return sorted(self._validators.keys(), key=lambda p: p.name)  # type: ignore[attr-defined]

    def validate(self, source: str, pattern: Pattern) -> list[ValidationIssue]:
        if pattern not in self._validators:  # type: ignore[attr-defined]
            raise ValueError(
                f"No validator for {pattern.name}. Supported: "
                + ", ".join(p.name for p in self.supported_patterns())
            )
        tree = ast.parse(source)
        return self._validators[pattern].validate(tree)  # type: ignore[attr-defined]

    def validate_all(self, source: str) -> list[ValidationIssue]:
        tree = ast.parse(source)
        issues: list[ValidationIssue] = []
        for validator in self._validators.values():  # type: ignore[attr-defined]
            issues.extend(validator.validate(tree))
        return issues


__all__ = ["PatternValidationEngine"]
