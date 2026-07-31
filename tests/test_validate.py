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
    """MEMENTO / PROTOTYPE / FLYWEIGHT / INTERPRETER / ITERATOR are the
    Group C patterns that intentionally have no validator (mirrors Java's
    COVERAGE.md decision — detection-only). Trying to validate one raises."""
    with pytest.raises(ValueError):
        PatternValidationEngine.get_instance().validate("class X: pass", Pattern.MEMENTO)


def test_factory_method_flags_missing_abc_inheritance() -> None:
    src = """
from abc import abstractmethod
class Dialog:
    @abstractmethod
    def create_button(self):
        pass
class WinDialog(Dialog):
    def create_button(self):
        return object()
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.FACTORY_METHOD)
    infos = [i for i in issues if i.severity is Severity.INFO]
    assert any("abc.ABC" in i.message for i in infos)


def test_factory_method_flags_no_concrete_creators() -> None:
    src = """
from abc import ABC, abstractmethod
class Dialog(ABC):
    @abstractmethod
    def create_button(self):
        pass
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.FACTORY_METHOD)
    warnings = [i for i in issues if i.severity is Severity.WARNING]
    assert any("no concrete" in i.message for i in warnings)


def test_factory_method_clean_implementation_is_quiet() -> None:
    """The canonical dialog.py example has an ABC creator, concrete creators,
    and typed factory methods — nothing to complain about."""
    from python_patterns_mcp.catalog import PatternExamplesLoader
    loader = PatternExamplesLoader.get_instance()
    for ex in loader.examples_for(Pattern.FACTORY_METHOD, include_source=True):
        issues = PatternValidationEngine.get_instance().validate(
            ex.source or "", Pattern.FACTORY_METHOD
        )
        errors_warnings = [
            i for i in issues if i.severity in (Severity.ERROR, Severity.WARNING)
        ]
        assert errors_warnings == [], f"{ex.file_name} produced: {errors_warnings}"


def test_decorator_flags_public_wrappee() -> None:
    src = """
class Wrapped:
    def op(self): return "x"
class LoggingDecorator:
    def __init__(self, wrappee: Wrapped):
        self.wrappee = wrappee  # public
    def op(self):
        return self.wrappee.op()
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.DECORATOR)
    warnings = [i for i in issues if i.severity is Severity.WARNING]
    assert any("public attribute" in i.message for i in warnings)


def test_decorator_clean_implementation_is_quiet() -> None:
    from python_patterns_mcp.catalog import PatternExamplesLoader
    loader = PatternExamplesLoader.get_instance()
    for ex in loader.examples_for(Pattern.DECORATOR, include_source=True):
        issues = PatternValidationEngine.get_instance().validate(
            ex.source or "", Pattern.DECORATOR
        )
        errors_warnings = [
            i for i in issues if i.severity in (Severity.ERROR, Severity.WARNING)
        ]
        assert errors_warnings == [], f"{ex.file_name} produced: {errors_warnings}"


def test_adapter_flags_public_adaptee() -> None:
    src = """
class Legacy:
    def specific(self): return 'x'
class BadAdapter:
    def __init__(self, adaptee: Legacy):
        self.adaptee = adaptee
    def request(self):
        return self.adaptee.specific()
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.ADAPTER)
    warnings = [i for i in issues if i.severity is Severity.WARNING]
    assert any("public attribute" in i.message for i in warnings)


def test_adapter_clean_examples_are_quiet() -> None:
    from python_patterns_mcp.catalog import PatternExamplesLoader
    loader = PatternExamplesLoader.get_instance()
    for ex in loader.examples_for(Pattern.ADAPTER, include_source=True):
        issues = PatternValidationEngine.get_instance().validate(
            ex.source or "", Pattern.ADAPTER
        )
        errors_warnings = [
            i for i in issues if i.severity in (Severity.ERROR, Severity.WARNING)
        ]
        assert errors_warnings == [], f"{ex.file_name} produced: {errors_warnings}"


def test_state_flags_missing_transitions() -> None:
    src = """
from abc import ABC, abstractmethod
class LightState(ABC):
    @abstractmethod
    def signal(self): ...
class Red(LightState):
    def signal(self): return 'STOP'
class Green(LightState):
    def signal(self): return 'GO'
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.STATE)
    infos = [i for i in issues if i.severity is Severity.INFO]
    assert any("state transitions" in i.message for i in infos)


def test_template_method_flags_missing_final() -> None:
    src = """
from abc import ABC, abstractmethod
class P(ABC):
    def run(self, x):
        return self.step_a(x) + self.step_b(x)
    @abstractmethod
    def step_a(self, x): ...
    @abstractmethod
    def step_b(self, x): ...
class C(P):
    def step_a(self, x): return 'a'
    def step_b(self, x): return 'b'
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.TEMPLATE_METHOD)
    infos = [i for i in issues if i.severity is Severity.INFO]
    assert any("@typing.final" in i.message for i in infos)


def test_composite_flags_public_children() -> None:
    src = """
class Tree:
    def __init__(self):
        self.children = []
    def add(self, c):
        self.children.append(c)
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.COMPOSITE)
    warnings = [i for i in issues if i.severity is Severity.WARNING]
    assert any("public attribute" in i.message for i in warnings)


def test_proxy_flags_public_subject() -> None:
    src = """
class RealThing:
    def op(self): return 'real'
class ThingProxy:
    def __init__(self):
        self.subject = None
    def op(self):
        if self.subject is None:
            self.subject = RealThing()
        return self.subject.op()
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.PROXY)
    warnings = [i for i in issues if i.severity is Severity.WARNING]
    assert any("public attribute" in i.message for i in warnings)


def test_new_group_a_examples_are_quiet() -> None:
    """Every canonical example for the newly-added Group A patterns must
    produce no ERROR/WARNING under its own validator."""
    from python_patterns_mcp.catalog import PatternExamplesLoader
    loader = PatternExamplesLoader.get_instance()
    for p in (
        Pattern.STATE,
        Pattern.COMMAND,
        Pattern.TEMPLATE_METHOD,
        Pattern.COMPOSITE,
        Pattern.PROXY,
    ):
        for ex in loader.examples_for(p, include_source=True):
            issues = PatternValidationEngine.get_instance().validate(ex.source or "", p)
            errors_warnings = [
                i for i in issues if i.severity in (Severity.ERROR, Severity.WARNING)
            ]
            assert errors_warnings == [], (
                f"{p.name} example {ex.file_name} produced: {errors_warnings}"
            )


def test_group_b_examples_are_quiet() -> None:
    """Every canonical example for a Group B pattern must produce no
    ERROR/WARNING under its own validator."""
    from python_patterns_mcp.catalog import PatternExamplesLoader
    loader = PatternExamplesLoader.get_instance()
    for p in (
        Pattern.ABSTRACT_FACTORY,
        Pattern.BRIDGE,
        Pattern.FACADE,
        Pattern.VISITOR,
        Pattern.CHAIN_OF_RESPONSIBILITY,
        Pattern.MEDIATOR,
    ):
        for ex in loader.examples_for(p, include_source=True):
            issues = PatternValidationEngine.get_instance().validate(ex.source or "", p)
            errors_warnings = [
                i for i in issues if i.severity in (Severity.ERROR, Severity.WARNING)
            ]
            assert errors_warnings == [], (
                f"{p.name} example {ex.file_name} produced: {errors_warnings}"
            )


def test_abstract_factory_flags_incomplete_concrete() -> None:
    src = """
from abc import ABC, abstractmethod
class Factory(ABC):
    @abstractmethod
    def create_a(self): ...
    @abstractmethod
    def create_b(self): ...
class Half(Factory):
    def create_a(self): return 'a'
    # missing create_b — should trigger WARNING
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.ABSTRACT_FACTORY)
    warnings = [i for i in issues if i.severity is Severity.WARNING]
    assert any("does not override" in i.message for i in warnings)


def test_bridge_flags_public_implementor() -> None:
    src = """
from abc import ABC, abstractmethod
class Device(ABC):
    @abstractmethod
    def on(self): ...
class Radio(Device):
    def on(self): pass
class Remote:
    def __init__(self, device: Device):
        self.device = device  # public
    def toggle(self):
        self.device.on()
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.BRIDGE)
    warnings = [i for i in issues if i.severity is Severity.WARNING]
    assert any("public attribute" in i.message for i in warnings)


def test_visitor_flags_missing_visit_method() -> None:
    src = """
from abc import ABC, abstractmethod
class Elem(ABC):
    @abstractmethod
    def accept(self, v: 'ShapeVisitor'): ...
class Circle(Elem):
    def accept(self, v: 'ShapeVisitor'):
        return v.visit_circle(self)
class Square(Elem):
    def accept(self, v: 'ShapeVisitor'):
        return v.visit_square(self)
class ShapeVisitor(ABC):
    @abstractmethod
    def visit_circle(self, c): ...
    @abstractmethod
    def visit_square(self, s): ...
class PartialVisitor(ShapeVisitor):
    def visit_circle(self, c): return 'c'
    # missing visit_square
"""
    issues = PatternValidationEngine.get_instance().validate(src, Pattern.VISITOR)
    warnings = [i for i in issues if i.severity is Severity.WARNING]
    assert any("does not override" in i.message for i in warnings)
