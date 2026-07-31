"""State — encapsulate state-dependent behaviour in objects.

The Context object delegates to a State object; the state can *swap itself
out* by assigning ``self._state = OtherState()``, and the Context's next
call routes to the new state's implementation. That's the pattern: the
state transitions live *inside* the state classes, not in a big ``if``
tree in the Context.

Compared to Strategy: State objects usually know about *each other* (they
choose the next state); Strategy objects don't. The mechanical shape is
otherwise the same.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class TrafficLightState(ABC):
    """The state interface. Each concrete state knows what happens on
    ``next()`` — the transition rule lives here."""

    @abstractmethod
    def next(self, ctx: "TrafficLight") -> None: ...

    @abstractmethod
    def signal(self) -> str: ...


class RedState(TrafficLightState):
    def next(self, ctx: "TrafficLight") -> None:
        ctx._state = GreenState()

    def signal(self) -> str:
        return "STOP"


class GreenState(TrafficLightState):
    def next(self, ctx: "TrafficLight") -> None:
        ctx._state = YellowState()

    def signal(self) -> str:
        return "GO"


class YellowState(TrafficLightState):
    def next(self, ctx: "TrafficLight") -> None:
        ctx._state = RedState()

    def signal(self) -> str:
        return "SLOW"


class TrafficLight:
    """The Context. Delegates every state-dependent operation to its
    current state; the state chooses the next state."""

    def __init__(self) -> None:
        self._state: TrafficLightState = RedState()

    def tick(self) -> None:
        self._state.next(self)

    def show(self) -> str:
        return self._state.signal()
