"""Thread-safe Singleton — the standard ``__new__`` recipe.

The Pythonic way to ensure exactly one instance of a class. Equivalent to
the Bill Pugh / "initialization-on-demand holder" idiom in Java, but Python
gets it almost for free thanks to ``__new__``.

For a stateless singleton, a *module* is usually the better answer — modules
are cached in :data:`sys.modules` and instantiated exactly once. Use this
class-based version when you need an object with lifecycle (open/close,
state) or when you want to allow subclasses.
"""

from __future__ import annotations

import threading
import time


class Singleton:
    """A thread-safe singleton class.

    Subclasses can override :meth:`_initialize` to add their own setup; it
    runs exactly once per process.
    """

    _instance: "Singleton | None" = None
    _lock: threading.Lock = threading.Lock()

    def __new__(cls, *args, **kwargs) -> "Singleton":
        # Double-checked locking: avoid the lock on the hot path once the
        # instance is created.
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst._initialize(*args, **kwargs)
                    cls._instance = inst
        return cls._instance

    def _initialize(self) -> None:
        """Hook for one-time setup. Override in subclasses if needed."""
        self.created_at_ns: int = time.monotonic_ns()


# Pythonic alternative #1: module-level constant
#
#     # mylogger.py
#     LOGGER = SomeLogger()
#     # ─── usage ───
#     from mylogger import LOGGER
#
# Pythonic alternative #2: enum singleton (immutable, hashable, picklable)
#
#     from enum import Enum
#     class Config(Enum):
#         INSTANCE = "instance"
#         def get(self, key): ...
