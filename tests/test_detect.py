"""Tests for the AST-based pattern detectors."""

from python_patterns_mcp.catalog import Pattern
from python_patterns_mcp.detect import PatternDetectionEngine


def _detect(source: str):
    return PatternDetectionEngine.get_instance().detect(source, origin="t.py")


def test_singleton_detected_strongly() -> None:
    src = """
import threading

class Logger:
    _instance = None
    _lock = threading.Lock()
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    @classmethod
    def get_instance(cls):
        return cls()
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.SINGLETON]
    assert len(hits) == 1
    assert hits[0].confidence >= 0.8
    assert hits[0].location == "Logger"


def test_plain_class_is_not_a_singleton() -> None:
    src = """
class JustAClass:
    def hello(self):
        return "hi"
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.SINGLETON]
    assert hits == []


def test_builder_detected() -> None:
    src = """
class CarBuilder:
    def __init__(self, make):
        self._make = make
    def seats(self, n):
        self._seats = n
        return self
    def gps(self, enabled=True):
        self._gps = enabled
        return self
    def build(self):
        return ("Car", self._make, self._seats)
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.BUILDER]
    assert len(hits) == 1
    assert hits[0].location == "CarBuilder"
    assert any("Builder" in s for s in hits[0].signals)


def test_strategy_detected_with_concrete_subclasses() -> None:
    src = """
from abc import ABC, abstractmethod

class SortStrategy(ABC):
    @abstractmethod
    def sort(self, xs): ...

class Asc(SortStrategy):
    def sort(self, xs): return sorted(xs)

class Desc(SortStrategy):
    def sort(self, xs): return sorted(xs, reverse=True)
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.STRATEGY]
    assert len(hits) == 1
    assert hits[0].location == "SortStrategy"
    assert hits[0].confidence >= 0.7


def test_observer_detected() -> None:
    src = """
import weakref
class Bus:
    def __init__(self):
        self._subs = weakref.WeakSet()
    def subscribe(self, listener):
        self._subs.add(listener)
    def unsubscribe(self, listener):
        self._subs.discard(listener)
    def emit(self, event):
        for s in list(self._subs):
            s(event)
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.OBSERVER]
    assert len(hits) == 1
    assert hits[0].location == "Bus"


def test_canonical_examples_are_detected() -> None:
    """The supplied canonical examples must be self-detected — sanity check."""
    from python_patterns_mcp.catalog import PatternExamplesLoader
    loader = PatternExamplesLoader.get_instance()
    for p in (Pattern.SINGLETON, Pattern.BUILDER, Pattern.STRATEGY, Pattern.OBSERVER):
        for ex in loader.examples_for(p, include_source=True):
            hits = [h for h in _detect(ex.source or "") if h.pattern is p]
            assert hits, f"{p.name} example {ex.file_name} not self-detected"
