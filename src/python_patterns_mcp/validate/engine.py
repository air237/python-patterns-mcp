"""Wire up the available pattern validators."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .abstract_factory import AbstractFactoryValidator
from .adapter import AdapterValidator
from .base import PatternValidator, ValidationIssue
from .bridge import BridgeValidator
from .builder import BuilderValidator
from .chain_of_responsibility import ChainOfResponsibilityValidator
from .command import CommandValidator
from .composite import CompositeValidator
from .decorator import DecoratorValidator
from .facade import FacadeValidator
from .factory_method import FactoryMethodValidator
from .mediator import MediatorValidator
from .proxy import ProxyValidator
from .singleton import SingletonValidator
from .state import StateValidator
from .strategy import StrategyValidator
from .template_method import TemplateMethodValidator
from .visitor import VisitorValidator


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
                    FactoryMethodValidator(),
                    DecoratorValidator(),
                    AdapterValidator(),
                    StateValidator(),
                    CommandValidator(),
                    TemplateMethodValidator(),
                    CompositeValidator(),
                    ProxyValidator(),
                    AbstractFactoryValidator(),
                    BridgeValidator(),
                    FacadeValidator(),
                    VisitorValidator(),
                    ChainOfResponsibilityValidator(),
                    MediatorValidator(),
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
