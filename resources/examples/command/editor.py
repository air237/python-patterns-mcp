"""Command — encapsulate an action (and its parameters) as a first-class object.

Every command has the same shape: an ``execute`` method (and, if you want
undo, ``undo``). Client code doesn't call the receiver directly — it hands
a command to an invoker (e.g. a UI button, a menu, a job queue), which
calls ``execute`` when appropriate.

The Pythonic degenerate case: since functions and lambdas are first-class,
a plain callable *is* a command. Use the class version when you want:

* undo/redo,
* serialisable/queueable commands (a lambda can't be pickled),
* commands with configurable parameters distinct from the receiver.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


class Command(ABC):
    """The command interface."""

    @abstractmethod
    def execute(self) -> None: ...

    @abstractmethod
    def undo(self) -> None: ...


@dataclass
class Editor:
    """The receiver — the object that actually does the work."""

    buffer: str = ""

    def insert(self, text: str, at: int) -> None:
        self.buffer = self.buffer[:at] + text + self.buffer[at:]

    def delete_range(self, start: int, end: int) -> None:
        self.buffer = self.buffer[:start] + self.buffer[end:]


@dataclass
class InsertCommand(Command):
    """A concrete command — encapsulates one insertion so it can be undone."""

    editor: Editor
    text: str
    at: int

    def execute(self) -> None:
        self.editor.insert(self.text, self.at)

    def undo(self) -> None:
        self.editor.delete_range(self.at, self.at + len(self.text))


@dataclass
class DeleteCommand(Command):
    """A concrete command — encapsulates one deletion (recording the deleted
    text so undo can reinsert it)."""

    editor: Editor
    start: int
    end: int
    _deleted: str = field(default="", init=False)

    def execute(self) -> None:
        self._deleted = self.editor.buffer[self.start:self.end]
        self.editor.delete_range(self.start, self.end)

    def undo(self) -> None:
        self.editor.insert(self._deleted, self.start)


class UndoHistory:
    """The invoker. Executes commands and remembers them so they can be
    undone in reverse order."""

    def __init__(self) -> None:
        self._history: list[Command] = []

    def do(self, cmd: Command) -> None:
        cmd.execute()
        self._history.append(cmd)

    def undo(self) -> None:
        if not self._history:
            return
        self._history.pop().undo()
