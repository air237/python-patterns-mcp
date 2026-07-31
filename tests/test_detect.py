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
    for p in (
        Pattern.SINGLETON,
        Pattern.BUILDER,
        Pattern.STRATEGY,
        Pattern.OBSERVER,
        Pattern.FACTORY_METHOD,
        Pattern.DECORATOR,
        Pattern.ADAPTER,
        Pattern.STATE,
        Pattern.COMMAND,
        Pattern.TEMPLATE_METHOD,
        Pattern.COMPOSITE,
        Pattern.PROXY,
        Pattern.ABSTRACT_FACTORY,
        Pattern.BRIDGE,
        Pattern.FACADE,
        Pattern.VISITOR,
        Pattern.CHAIN_OF_RESPONSIBILITY,
        Pattern.MEDIATOR,
        Pattern.PROTOTYPE,
        Pattern.FLYWEIGHT,
        Pattern.INTERPRETER,
        Pattern.ITERATOR,
        Pattern.MEMENTO,
    ):
        for ex in loader.examples_for(p, include_source=True):
            hits = [h for h in _detect(ex.source or "") if h.pattern is p]
            assert hits, f"{p.name} example {ex.file_name} not self-detected"


def test_factory_method_detected_with_concrete_creators() -> None:
    src = """
from abc import ABC, abstractmethod

class Button(ABC):
    @abstractmethod
    def render(self): ...

class WinButton(Button):
    def render(self): return "win"

class Dialog(ABC):
    @abstractmethod
    def create_button(self) -> Button: ...
    def render(self):
        return self.create_button().render()

class WinDialog(Dialog):
    def create_button(self) -> Button:
        return WinButton()
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.FACTORY_METHOD]
    assert len(hits) == 1
    assert hits[0].location == "Dialog"
    assert hits[0].confidence >= 0.6


def test_factory_method_without_concrete_creators_is_not_flagged() -> None:
    """A pure ABC with an abstract factory-shaped method but no concrete
    subclass is more likely Template Method or a plain ABC — don't nag."""
    src = """
from abc import ABC, abstractmethod
class Dialog(ABC):
    @abstractmethod
    def create_button(self): ...
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.FACTORY_METHOD]
    assert hits == []


def test_decorator_detected_with_forwarding() -> None:
    src = """
from abc import ABC, abstractmethod
class Notifier(ABC):
    @abstractmethod
    def send(self, msg): ...
class LoggingDecorator(Notifier):
    def __init__(self, wrappee: Notifier):
        self._wrappee = wrappee
    def send(self, msg):
        return self._wrappee.send(msg)
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.DECORATOR]
    assert len(hits) == 1
    assert hits[0].location == "LoggingDecorator"


def test_plain_composition_is_not_a_decorator() -> None:
    """A class that stores another object as a public attribute and never
    delegates to it is composition, not Decorator."""
    src = """
class Holder:
    def __init__(self, thing):
        self.thing = thing  # not stored as canonical wrappee name
    def own_method(self):
        return 42
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.DECORATOR]
    assert hits == []


def test_adapter_object_adapter_detected() -> None:
    src = """
class Legacy:
    def specific(self): return 'legacy'
class TargetAdapter:
    def __init__(self, adaptee: Legacy):
        self._adaptee = adaptee
    def request(self):
        return self._adaptee.specific()
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.ADAPTER]
    assert len(hits) == 1
    assert hits[0].location == "TargetAdapter"


def test_adapter_without_delegation_and_without_adapter_name_is_not_flagged() -> None:
    """A class that just stores something doesn't get labelled Adapter."""
    src = """
class NotAnAdapter:
    def __init__(self, x):
        self._data = x
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.ADAPTER]
    assert hits == []


def test_state_detected_with_transitions() -> None:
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
    hits = [h for h in _detect(src) if h.pattern is Pattern.STATE]
    assert len(hits) == 1
    assert hits[0].location == "LightState"


def test_strategy_without_transitions_is_not_state() -> None:
    """Strategy has abstract subclasses too, but no _state transitions."""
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
    hits = [h for h in _detect(src) if h.pattern is Pattern.STATE]
    assert hits == []


def test_command_detected() -> None:
    src = """
from abc import ABC, abstractmethod
class Command(ABC):
    @abstractmethod
    def execute(self): ...
    @abstractmethod
    def undo(self): ...
class Insert(Command):
    def __init__(self, buf, text):
        self.buf = buf
        self.text = text
    def execute(self):
        self.buf.append(self.text)
    def undo(self):
        self.buf.pop()
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.COMMAND]
    assert len(hits) == 1
    assert hits[0].location == "Command"


def test_template_method_detected() -> None:
    src = """
from abc import ABC, abstractmethod
class Processor(ABC):
    def run(self, x):
        prepared = self.prepare(x)
        return self.finish(prepared)
    @abstractmethod
    def prepare(self, x): ...
    @abstractmethod
    def finish(self, x): ...
class CsvProcessor(Processor):
    def prepare(self, x): return x.upper()
    def finish(self, x): return f'csv({x})'
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.TEMPLATE_METHOD]
    assert len(hits) == 1
    assert hits[0].location == "Processor"


def test_composite_detected() -> None:
    src = """
from abc import ABC, abstractmethod
class Node(ABC):
    @abstractmethod
    def size(self): ...
class Leaf(Node):
    def __init__(self, s):
        self.s = s
    def size(self):
        return self.s
class Tree(Node):
    def __init__(self):
        self._children = []
    def add(self, c):
        self._children.append(c)
        return self
    def size(self):
        return sum(c.size() for c in self._children)
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.COMPOSITE]
    assert len(hits) == 1
    assert hits[0].location == "Tree"


def test_proxy_detected() -> None:
    src = """
from abc import ABC, abstractmethod
class Video(ABC):
    @abstractmethod
    def play(self): ...
class RealVideo(Video):
    def __init__(self, url):
        self.url = url
    def play(self):
        return self.url
class VideoProxy(Video):
    def __init__(self, url):
        self._url = url
        self._subject = None
    def play(self):
        if self._subject is None:
            self._subject = RealVideo(self._url)
        return self._subject.play()
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.PROXY]
    assert len(hits) == 1
    assert hits[0].location == "VideoProxy"


def test_abstract_factory_detected() -> None:
    src = """
from abc import ABC, abstractmethod
class GUIFactory(ABC):
    @abstractmethod
    def create_button(self): ...
    @abstractmethod
    def create_checkbox(self): ...
class WinFactory(GUIFactory):
    def create_button(self): return 'wb'
    def create_checkbox(self): return 'wc'
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.ABSTRACT_FACTORY]
    assert len(hits) == 1
    assert hits[0].location == "GUIFactory"


def test_factory_method_with_one_method_is_not_abstract_factory() -> None:
    src = """
from abc import ABC, abstractmethod
class Dialog(ABC):
    @abstractmethod
    def create_button(self): ...
class WinDialog(Dialog):
    def create_button(self): return 'wb'
"""
    # Factory Method has 1 method — Abstract Factory needs 2+.
    af_hits = [h for h in _detect(src) if h.pattern is Pattern.ABSTRACT_FACTORY]
    assert af_hits == []


def test_bridge_detected() -> None:
    src = """
from abc import ABC, abstractmethod
class Device(ABC):
    @abstractmethod
    def on(self): ...
class Radio(Device):
    def on(self): return 'radio'
class Remote:
    def __init__(self, device: Device):
        self._device = device
    def toggle(self):
        self._device.on()
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.BRIDGE]
    assert len(hits) == 1
    assert hits[0].location == "Remote"


def test_facade_detected() -> None:
    src = """
class A:
    def do_a(self): return 'a'
class B:
    def do_b(self, x): return f'B{x}'
class C:
    def do_c(self, x): return f'C{x}'
class Facade:
    def __init__(self):
        self._a = A()
        self._b = B()
        self._c = C()
    def perform(self):
        return self._c.do_c(self._b.do_b(self._a.do_a()))
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.FACADE]
    assert len(hits) == 1
    assert hits[0].location == "Facade"


def test_visitor_detected() -> None:
    src = """
from abc import ABC, abstractmethod
class ShapeVisitor(ABC):
    @abstractmethod
    def visit_circle(self, c): ...
    @abstractmethod
    def visit_square(self, s): ...
class Print(ShapeVisitor):
    def visit_circle(self, c): return 'c'
    def visit_square(self, s): return 's'
class Circle:
    def accept(self, v: 'ShapeVisitor'):
        return v.visit_circle(self)
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.VISITOR]
    assert len(hits) == 1
    assert hits[0].location == "ShapeVisitor"


def test_chain_of_responsibility_detected() -> None:
    src = """
from abc import ABC, abstractmethod
class Handler(ABC):
    def __init__(self):
        self._next = None
    def set_next(self, h):
        self._next = h
        return h
    def handle(self, req):
        if self.can_handle(req):
            return self._process(req)
        if self._next:
            return self._next.handle(req)
        return None
    @abstractmethod
    def can_handle(self, req): ...
    @abstractmethod
    def _process(self, req): ...
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.CHAIN_OF_RESPONSIBILITY]
    assert len(hits) == 1
    assert hits[0].location == "Handler"


def test_mediator_detected() -> None:
    src = """
from abc import ABC, abstractmethod
class ChatMediator(ABC):
    @abstractmethod
    def notify(self, sender, event): ...
class Alice:
    def __init__(self, m: ChatMediator):
        self._mediator = m
    def send(self, msg):
        self._mediator.notify(self, msg)
class Bob:
    def __init__(self, m: ChatMediator):
        self._mediator = m
    def send(self, msg):
        self._mediator.notify(self, msg)
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.MEDIATOR]
    assert len(hits) == 1
    assert hits[0].location == "ChatMediator"


def test_prototype_detected() -> None:
    src = """
import copy
class Enemy:
    def clone(self):
        return copy.deepcopy(self)
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.PROTOTYPE]
    assert len(hits) == 1
    assert hits[0].location == "Enemy"


def test_prototype_ignores_method_named_clone_that_doesnt_clone() -> None:
    src = """
class Ledger:
    def clone(self):
        return 'a string, not a clone'
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.PROTOTYPE]
    assert hits == []


def test_flyweight_detected() -> None:
    src = """
class GlyphFactory:
    def __init__(self):
        self._cache = {}
    def get(self, ch):
        if ch not in self._cache:
            self._cache[ch] = object()
        return self._cache[ch]
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.FLYWEIGHT]
    assert len(hits) == 1
    assert hits[0].location == "GlyphFactory"


def test_interpreter_detected() -> None:
    src = """
from abc import ABC, abstractmethod
class Expr(ABC):
    @abstractmethod
    def interpret(self, ctx): ...
class Var(Expr):
    def __init__(self, name):
        self.name = name
    def interpret(self, ctx):
        return ctx[self.name]
class Not(Expr):
    def __init__(self, e):
        self.e = e
    def interpret(self, ctx):
        return not self.e.interpret(ctx)
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.INTERPRETER]
    assert len(hits) == 1
    assert hits[0].location == "Expr"


def test_iterator_detected() -> None:
    src = """
class Iter:
    def __init__(self, items):
        self._items = items
        self._i = 0
    def __iter__(self):
        return self
    def __next__(self):
        if self._i >= len(self._items):
            raise StopIteration
        v = self._items[self._i]
        self._i += 1
        return v
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.ITERATOR]
    assert any(h.location == "Iter" for h in hits)


def test_memento_detected() -> None:
    src = """
from dataclasses import dataclass

@dataclass(frozen=True)
class DocMemento:
    text: str

class Doc:
    def __init__(self):
        self.text = ''
    def save(self) -> DocMemento:
        return DocMemento(text=self.text)
    def restore(self, m: DocMemento) -> None:
        self.text = m.text
"""
    hits = [h for h in _detect(src) if h.pattern is Pattern.MEMENTO]
    assert len(hits) == 1
    assert hits[0].location == "Doc"
