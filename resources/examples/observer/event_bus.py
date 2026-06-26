"""Observer (a.k.a. Pub-Sub) — subscribers react to publisher events.

Two pitfalls the example handles explicitly:

* **Concurrent-modification** during emit: iterate over a *snapshot* of the
  subscriber list, not the live one. A subscriber that unsubscribes itself
  during ``notify`` would otherwise mutate the list mid-iteration.
* **Listener leaks**: ``weakref.WeakSet`` lets short-lived subscribers be
  garbage-collected without the publisher holding them alive. Bound methods
  need :class:`weakref.WeakMethod` because plain ``weakref`` can't hold them.
"""

from __future__ import annotations

import weakref
from typing import Callable, Protocol


class Observer(Protocol):
    """Anything callable with ``(event: object) -> None`` is an Observer."""

    def __call__(self, event: object) -> None: ...


class EventBus:
    """A minimal Observer hub.

    Holds subscribers weakly so they can be garbage-collected when their
    last strong reference goes away.
    """

    def __init__(self) -> None:
        self._listeners: weakref.WeakSet[Observer] = weakref.WeakSet()
        self._strong: list[Observer] = []  # for closures/lambdas (no __weakref__)

    def subscribe(self, observer: Observer, *, weak: bool = True) -> None:
        if weak and hasattr(observer, "__weakref__"):
            self._listeners.add(observer)
        else:
            # Closures, lambdas, and partials cannot be weakly referenced —
            # the caller asked for strong ownership in that case.
            self._strong.append(observer)

    def unsubscribe(self, observer: Observer) -> None:
        self._listeners.discard(observer)
        try:
            self._strong.remove(observer)
        except ValueError:
            pass

    def emit(self, event: object) -> int:
        """Notify every subscriber. Returns the number of subscribers notified.

        Iterates over a snapshot — safe if a subscriber unsubscribes itself
        during notification.
        """
        notified = 0
        snapshot: list[Observer] = list(self._listeners) + list(self._strong)
        for listener in snapshot:
            try:
                listener(event)
                notified += 1
            except Exception:  # noqa: BLE001 — one bad listener must not break the rest
                # Real implementations would log here; the pattern matters,
                # not the logging.
                pass
        return notified


class CountingObserver:
    """Example concrete observer — increments a counter on every event."""

    def __init__(self) -> None:
        self.count = 0

    def __call__(self, event: object) -> None:
        self.count += 1
