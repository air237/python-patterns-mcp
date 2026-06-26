"""The 23 Gang of Four design patterns as a pure-metadata Python enum.

Pattern ordering follows refactoring.guru: Creational (5), Structural (7),
Behavioral (11). Total: 23.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

REFACTORING_GURU_BASE = "https://refactoring.guru/design-patterns/"


class PatternCategory(Enum):
    """The three GoF categories."""

    CREATIONAL = "Creational"
    STRUCTURAL = "Structural"
    BEHAVIORAL = "Behavioral"


@dataclass(frozen=True, slots=True)
class _PatternInfo:
    category: PatternCategory
    display_name: str
    slug: str


class Pattern(Enum):
    """The 23 GoF design patterns. Pure metadata — richer fields (intent,
    problem, applicability) live in resources/catalog/patterns.json and are
    loaded by :class:`PatternRegistry`.
    """

    # ── Creational ────────────────────────────────────────────────────────
    ABSTRACT_FACTORY = _PatternInfo(
        PatternCategory.CREATIONAL, "Abstract Factory", "abstract-factory"
    )
    BUILDER = _PatternInfo(PatternCategory.CREATIONAL, "Builder", "builder")
    FACTORY_METHOD = _PatternInfo(
        PatternCategory.CREATIONAL, "Factory Method", "factory-method"
    )
    PROTOTYPE = _PatternInfo(PatternCategory.CREATIONAL, "Prototype", "prototype")
    SINGLETON = _PatternInfo(PatternCategory.CREATIONAL, "Singleton", "singleton")

    # ── Structural ────────────────────────────────────────────────────────
    ADAPTER = _PatternInfo(PatternCategory.STRUCTURAL, "Adapter", "adapter")
    BRIDGE = _PatternInfo(PatternCategory.STRUCTURAL, "Bridge", "bridge")
    COMPOSITE = _PatternInfo(PatternCategory.STRUCTURAL, "Composite", "composite")
    DECORATOR = _PatternInfo(PatternCategory.STRUCTURAL, "Decorator", "decorator")
    FACADE = _PatternInfo(PatternCategory.STRUCTURAL, "Facade", "facade")
    FLYWEIGHT = _PatternInfo(PatternCategory.STRUCTURAL, "Flyweight", "flyweight")
    PROXY = _PatternInfo(PatternCategory.STRUCTURAL, "Proxy", "proxy")

    # ── Behavioral ────────────────────────────────────────────────────────
    CHAIN_OF_RESPONSIBILITY = _PatternInfo(
        PatternCategory.BEHAVIORAL, "Chain of Responsibility", "chain-of-responsibility"
    )
    COMMAND = _PatternInfo(PatternCategory.BEHAVIORAL, "Command", "command")
    INTERPRETER = _PatternInfo(
        PatternCategory.BEHAVIORAL, "Interpreter", "interpreter"
    )
    ITERATOR = _PatternInfo(PatternCategory.BEHAVIORAL, "Iterator", "iterator")
    MEDIATOR = _PatternInfo(PatternCategory.BEHAVIORAL, "Mediator", "mediator")
    MEMENTO = _PatternInfo(PatternCategory.BEHAVIORAL, "Memento", "memento")
    OBSERVER = _PatternInfo(PatternCategory.BEHAVIORAL, "Observer", "observer")
    STATE = _PatternInfo(PatternCategory.BEHAVIORAL, "State", "state")
    STRATEGY = _PatternInfo(PatternCategory.BEHAVIORAL, "Strategy", "strategy")
    TEMPLATE_METHOD = _PatternInfo(
        PatternCategory.BEHAVIORAL, "Template Method", "template-method"
    )
    VISITOR = _PatternInfo(PatternCategory.BEHAVIORAL, "Visitor", "visitor")

    # ── Accessors ─────────────────────────────────────────────────────────
    @property
    def category(self) -> PatternCategory:
        return self.value.category

    @property
    def display_name(self) -> str:
        return self.value.display_name

    @property
    def slug(self) -> str:
        return self.value.slug

    @property
    def reference_url(self) -> str:
        return REFACTORING_GURU_BASE + self.slug

    # ── Lookup ────────────────────────────────────────────────────────────
    @classmethod
    def from_key(cls, key: str) -> Pattern:
        """Resolve a Pattern from a free-form identifier (enum name, slug, or
        display name — case-insensitive)."""

        if not key or not key.strip():
            raise ValueError("Pattern key must be non-blank")

        normalized = key.strip()

        # 1) enum name match (case-insensitive, _ and - interchangeable)
        name_candidate = normalized.upper().replace("-", "_").replace(" ", "_")
        for p in cls:
            if p.name == name_candidate:
                return p

        # 2) slug match (- and _ interchangeable, spaces too)
        slug_candidate = normalized.lower().replace("_", "-").replace(" ", "-")
        for p in cls:
            if p.slug == slug_candidate:
                return p

        # 3) display name match (case-insensitive)
        for p in cls:
            if p.display_name.casefold() == normalized.casefold():
                return p

        raise ValueError(f"Unknown design pattern: {key!r}")
