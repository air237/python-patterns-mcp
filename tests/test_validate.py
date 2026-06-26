"""Tests for the pattern validators."""

import pytest

from python_patterns_mcp.catalog import Pattern
from python_patterns_mcp.validate import PatternValidationEngine, Severity


def test_singleton_warns_about_init_with_new_present() -> None:
    bad = """
class Logger:
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    def __init__(self):
        self.log = []
"""
    issues = PatternValidationEngine.get_instance().validate(bad, Pattern.SINGLETON)
    msgs = [i.message for i in issues if i.severity is Severity.WARNING]
    assert any("__new__ and __init__" in m for m in msgs)


def test_singleton_clean_implementation_has_no_errors() -> None:
    good = """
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
    issues = PatternValidationEngine.get_instance().validate(good, Pattern.SINGLETON)
    errors = [i for i in issues if i.severity is Severity.ERROR]
    warnings = [i for i in issues if i.severity is Severity.WARNING]
    assert errors == []
    assert warnings == []


def test_builder_flags_setter_without_return_self() -> None:
    broken = """
class CarBuilder:
    def __init__(self):
        self._seats = 4
    def seats(self, n):
        self._seats = n
        # ← bug: forgot 'return self'
    def build(self):
        return ("Car", self._seats)
"""
    issues = PatternValidationEngine.get_instance().validate(broken, Pattern.BUILDER)
    errors = [i for i in issues if i.severity is Severity.ERROR]
    assert errors, f"Expected at least one ERROR but got {issues}"
    assert any("return self" in i.suggestion for i in errors)


def test_validate_all_runs_every_validator() -> None:
    src = """
class Singleton:
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    def __init__(self):
        pass
"""
    all_issues = PatternValidationEngine.get_instance().validate_all(src)
    # Singleton-style issues at minimum.
    assert any(i.pattern is Pattern.SINGLETON for i in all_issues)


def test_validate_unsupported_pattern_raises() -> None:
    with pytest.raises(ValueError):
        PatternValidationEngine.get_instance().validate("class X: pass", Pattern.VISITOR)
