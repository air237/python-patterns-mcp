"""Wire up the available pattern detectors."""

from __future__ import annotations

import ast

from ..catalog import Pattern
from .abstract_factory import AbstractFactoryDetector
from .adapter import AdapterDetector
from .base import DetectedPattern
from .bridge import BridgeDetector
from .builder import BuilderDetector
from .chain_of_responsibility import ChainOfResponsibilityDetector
from .command import CommandDetector
from .composite import CompositeDetector
from .decorator import DecoratorDetector
from .facade import FacadeDetector
from .factory_method import FactoryMethodDetector
from .flyweight import FlyweightDetector
from .interpreter import InterpreterDetector
from .iterator import IteratorDetector
from .mediator import MediatorDetector
from .memento import MementoDetector
from .observer import ObserverDetector
from .prototype import PrototypeDetector
from .proxy import ProxyDetector
from .singleton import SingletonDetector
from .state import StateDetector
from .strategy import StrategyDetector
from .template_method import TemplateMethodDetector
from .visitor import VisitorDetector


class PatternDetectionEngine:
    """Runs every registered detector against a parsed Python AST."""

    _instance: PatternDetectionEngine | None = None

    def __new__(cls) -> PatternDetectionEngine:
        if cls._instance is None:
            inst = super().__new__(cls)
            inst._detectors = [  # type: ignore[attr-defined]
                SingletonDetector(),
                BuilderDetector(),
                StrategyDetector(),
                ObserverDetector(),
                FactoryMethodDetector(),
                DecoratorDetector(),
                AdapterDetector(),
                StateDetector(),
                CommandDetector(),
                TemplateMethodDetector(),
                CompositeDetector(),
                ProxyDetector(),
                AbstractFactoryDetector(),
                BridgeDetector(),
                FacadeDetector(),
                VisitorDetector(),
                ChainOfResponsibilityDetector(),
                MediatorDetector(),
                PrototypeDetector(),
                FlyweightDetector(),
                InterpreterDetector(),
                IteratorDetector(),
                MementoDetector(),
            ]
            cls._instance = inst
        return cls._instance

    @classmethod
    def get_instance(cls) -> PatternDetectionEngine:
        return cls()

    def supported_patterns(self) -> list[Pattern]:
        return [d.pattern for d in self._detectors]  # type: ignore[attr-defined]

    def detect(self, source: str, *, origin: str = "<inline>") -> list[DetectedPattern]:
        tree = ast.parse(source)  # raises SyntaxError on bad source — caller catches.
        hits: list[DetectedPattern] = []
        for det in self._detectors:  # type: ignore[attr-defined]
            try:
                hits.extend(det.detect(tree, origin=origin))
            except Exception as e:  # noqa: BLE001 — keep batch alive
                # A buggy detector must not abort the whole run.
                # Real implementations log this; emit a synthetic hit so callers
                # see the failure.
                hits.append(
                    DetectedPattern(
                        pattern=det.pattern,
                        location="<detector-error>",
                        file=origin,
                        line=0,
                        confidence=0.0,
                        signals=[f"detector failed: {type(e).__name__}: {e}"],
                    )
                )
        return hits


__all__ = ["PatternDetectionEngine"]
