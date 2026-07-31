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


def test_factory_method_make_creator_abstract_adds_abc() -> None:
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
    res = ENGINE.apply(src, refactoring_id="factory-method-make-creator-abstract")
    assert res.changed is True
    assert "class Dialog(ABC)" in res.source
    assert "from abc import" in res.source and "ABC" in res.source


def test_factory_method_make_creator_abstract_is_idempotent() -> None:
    src = """
from abc import ABC, abstractmethod

class Dialog(ABC):
    @abstractmethod
    def create_button(self):
        pass
"""
    res = ENGINE.apply(src, refactoring_id="factory-method-make-creator-abstract")
    assert res.changed is False


def test_factory_method_make_creator_abstract_leaves_non_creators_alone() -> None:
    """The refactoring must NOT touch a class whose abstract methods don't
    look like factory methods."""
    src = """
from abc import abstractmethod

class Shape:
    @abstractmethod
    def area(self):
        pass
"""
    res = ENGINE.apply(src, refactoring_id="factory-method-make-creator-abstract")
    assert res.changed is False


def test_decorator_privatize_wrappee_renames_public_attr() -> None:
    src = """
class Wrapped:
    def op(self): return "x"
class Log:
    def __init__(self, wrappee: Wrapped):
        self.wrappee = wrappee
    def op(self):
        return self.wrappee.op()
"""
    res = ENGINE.apply(src, refactoring_id="decorator-privatize-wrappee")
    assert res.changed is True
    assert "self._wrappee" in res.source
    assert "self.wrappee =" not in res.source
    assert "self.wrappee." not in res.source


def test_decorator_privatize_wrappee_is_idempotent() -> None:
    src = """
class Wrapped:
    def op(self): return "x"
class Log:
    def __init__(self, wrappee: Wrapped):
        self._wrappee = wrappee
    def op(self):
        return self._wrappee.op()
"""
    res = ENGINE.apply(src, refactoring_id="decorator-privatize-wrappee")
    assert res.changed is False


def test_adapter_privatize_adaptee_renames_public_attr() -> None:
    src = """
class Legacy:
    def specific(self): return 'legacy'
class MyAdapter:
    def __init__(self, adaptee: Legacy):
        self.adaptee = adaptee
    def request(self):
        return self.adaptee.specific()
"""
    res = ENGINE.apply(src, refactoring_id="adapter-privatize-adaptee")
    assert res.changed is True
    assert "self._adaptee" in res.source
    # Also make sure any remaining ``self.adaptee`` was renamed everywhere.
    assert "self.adaptee." not in res.source
    assert "self.adaptee =" not in res.source


def test_adapter_privatize_adaptee_is_idempotent() -> None:
    src = """
class Legacy:
    def specific(self): return 'x'
class MyAdapter:
    def __init__(self, adaptee: Legacy):
        self._adaptee = adaptee
    def request(self):
        return self._adaptee.specific()
"""
    res = ENGINE.apply(src, refactoring_id="adapter-privatize-adaptee")
    assert res.changed is False


def test_state_mark_implementations_final_adds_decorators() -> None:
    src = """
from abc import ABC, abstractmethod
class LightState(ABC):
    @abstractmethod
    def signal(self): ...
class RedState(LightState):
    def signal(self): return 'STOP'
    def next(self, ctx):
        ctx._state = GreenState()
class GreenState(LightState):
    def signal(self): return 'GO'
    def next(self, ctx):
        ctx._state = RedState()
"""
    res = ENGINE.apply(src, refactoring_id="state-mark-implementations-final")
    assert res.changed is True
    assert "@final" in res.source
    assert "from typing import" in res.source
    # Idempotent.
    res2 = ENGINE.apply(res.source, refactoring_id="state-mark-implementations-final")
    assert res2.changed is False


def test_command_mark_implementations_final_adds_decorators() -> None:
    src = """
from abc import ABC, abstractmethod
class MyCommand(ABC):
    @abstractmethod
    def execute(self): ...
class Insert(MyCommand):
    def execute(self): pass
class Delete(MyCommand):
    def execute(self): pass
"""
    res = ENGINE.apply(src, refactoring_id="command-mark-implementations-final")
    assert res.changed is True
    assert "@final" in res.source


def test_template_method_mark_final_adds_decorator() -> None:
    src = """
from abc import ABC, abstractmethod
class P(ABC):
    def run(self, x):
        return self.a(x) + self.b(x)
    @abstractmethod
    def a(self, x): ...
    @abstractmethod
    def b(self, x): ...
class C(P):
    def a(self, x): return 'a'
    def b(self, x): return 'b'
"""
    res = ENGINE.apply(src, refactoring_id="template-method-mark-final")
    assert res.changed is True
    assert "@final" in res.source
    assert "def run" in res.source


def test_composite_privatize_children_renames() -> None:
    src = """
class Tree:
    def __init__(self):
        self.children = []
    def add(self, c):
        self.children.append(c)
        return self
"""
    res = ENGINE.apply(src, refactoring_id="composite-privatize-children")
    assert res.changed is True
    assert "self._children" in res.source
    assert "self.children" not in res.source


def test_proxy_privatize_subject_renames() -> None:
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
    res = ENGINE.apply(src, refactoring_id="proxy-privatize-subject")
    assert res.changed is True
    assert "self._subject" in res.source
    assert "self.subject" not in res.source


def test_observer_snapshot_iteration_wraps_iter() -> None:
    src = """
class Bus:
    def __init__(self):
        self._listeners = []
    def subscribe(self, l):
        self._listeners.append(l)
    def emit(self, event):
        for l in self._listeners:
            l(event)
"""
    res = ENGINE.apply(src, refactoring_id="observer-snapshot-iteration")
    assert res.changed is True
    assert "for l in list(self._listeners)" in res.source
    # Idempotent — running again on the wrapped source is a no-op.
    res2 = ENGINE.apply(res.source, refactoring_id="observer-snapshot-iteration")
    assert res2.changed is False


def test_observer_snapshot_iteration_leaves_non_observers_alone() -> None:
    src = """
class Bag:
    def __init__(self):
        self._items = []
    def add(self, x):
        self._items.append(x)
    def show(self):
        for i in self._items:
            print(i)
"""
    res = ENGINE.apply(src, refactoring_id="observer-snapshot-iteration")
    assert res.changed is False


def test_singleton_add_threading_lock_adds_dcl() -> None:
    src = """
class Logger:
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
"""
    res = ENGINE.apply(src, refactoring_id="singleton-add-threading-lock")
    assert res.changed is True
    assert "with cls._lock" in res.source
    assert "import threading" in res.source
    # Idempotent.
    res2 = ENGINE.apply(res.source, refactoring_id="singleton-add-threading-lock")
    assert res2.changed is False


def test_singleton_add_get_instance_adds_classmethod() -> None:
    src = """
class Logger:
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
"""
    res = ENGINE.apply(src, refactoring_id="singleton-add-get-instance")
    assert res.changed is True
    assert "def get_instance" in res.source
    assert "@classmethod" in res.source
    # Idempotent.
    res2 = ENGINE.apply(res.source, refactoring_id="singleton-add-get-instance")
    assert res2.changed is False


def test_singleton_add_get_instance_leaves_non_singletons_alone() -> None:
    src = """
class NotASingleton:
    def hello(self):
        return "hi"
"""
    res = ENGINE.apply(src, refactoring_id="singleton-add-get-instance")
    assert res.changed is False
