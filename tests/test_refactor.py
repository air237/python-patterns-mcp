"""Tests for the refactorings."""

import pytest

from python_patterns_mcp.refactor import PatternRefactoringEngine, RefactoringError

ENGINE = PatternRefactoringEngine.get_instance()


def test_add_new_guard_inserts_dunder_new() -> None:
    src = """
class Logger:
    _instance = None
    def __init__(self):
        self.log = []
"""
    res = ENGINE.apply(src, refactoring_id="singleton-add-new-guard")
    assert res.changed is True
    assert "def __new__(cls" in res.source
    assert "cls._instance" in res.source


def test_add_new_guard_is_idempotent() -> None:
    src = """
class Logger:
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    def __init__(self):
        self.log = []
"""
    res = ENGINE.apply(src, refactoring_id="singleton-add-new-guard")
    assert res.changed is False


def test_add_init_once_guard_inserts_guard() -> None:
    src = """
class Logger:
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    def __init__(self):
        self.log = []
"""
    res = ENGINE.apply(src, refactoring_id="singleton-add-init-once-guard")
    assert res.changed is True
    assert "_initialized" in res.source
    # Rerun → idempotent.
    res2 = ENGINE.apply(res.source, refactoring_id="singleton-add-init-once-guard")
    assert res2.changed is False


def test_unknown_refactoring_raises() -> None:
    with pytest.raises(RefactoringError):
        ENGINE.apply("class X: pass", refactoring_id="does-not-exist")


def test_refactored_singleton_runs() -> None:
    """End-to-end: take a non-singleton class, refactor it, and verify it
    behaves like a singleton."""
    src = """
class Counter:
    _instance = None
    def __init__(self):
        self.n = 0
    def inc(self):
        self.n += 1
"""
    res = ENGINE.apply(src, refactoring_id="singleton-add-new-guard")
    res2 = ENGINE.apply(res.source, refactoring_id="singleton-add-init-once-guard")
    ns: dict = {}
    exec(res2.source, ns)
    Counter = ns["Counter"]
    a, b = Counter(), Counter()
    assert a is b
    a.inc()
    b.inc()
    # Same instance ⇒ both increments hit the same counter.
    assert a.n == 2
