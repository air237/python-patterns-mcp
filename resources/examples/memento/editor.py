"""Memento — capture and later restore an object's internal state without
exposing its innards.

Three participants:

* **Originator** — the object whose state we want to snapshot;
* **Memento** — an immutable snapshot object; the originator can read from
  it, everyone else sees an opaque token;
* **Caretaker** — holds mementos, hands them back to the originator for
  restoration. Never inspects a memento's contents.

Classic use case: undo/redo history.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class EditorMemento:
    """Opaque snapshot of :class:`Editor` state.

    Frozen and slotted so the caretaker can't tamper with it.
    """

    buffer: str
    cursor: int


class Editor:
    """The originator."""

    def __init__(self) -> None:
        self.buffer = ""
        self.cursor = 0

    def type(self, text: str) -> None:
        self.buffer = self.buffer[:self.cursor] + text + self.buffer[self.cursor:]
        self.cursor += len(text)

    # ── The two Memento operations on the originator ────────────────

    def save(self) -> EditorMemento:
        return EditorMemento(buffer=self.buffer, cursor=self.cursor)

    def restore(self, memento: EditorMemento) -> None:
        self.buffer = memento.buffer
        self.cursor = memento.cursor


@dataclass
class UndoHistory:
    """The caretaker. Holds mementos but never opens them.

    The dataclass has one field: a stack of mementos. The API is intentionally
    small — push/pop only.
    """

    _stack: list[EditorMemento] = field(default_factory=list)

    def push(self, memento: EditorMemento) -> None:
        self._stack.append(memento)

    def pop(self) -> EditorMemento | None:
        return self._stack.pop() if self._stack else None
