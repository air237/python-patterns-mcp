"""Composite — treat individual objects and groups of objects uniformly.

Everything conforms to the same ``Component`` interface: leaves and
composites. A composite delegates recursively to its children. Client
code never distinguishes between them.

Classic use case: file-system trees, GUI widget trees, arithmetic
expression trees, hierarchical organisation charts.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class FSNode(ABC):
    """The uniform Component interface — leaves *and* composites."""

    @abstractmethod
    def size(self) -> int: ...

    @abstractmethod
    def render(self, indent: int = 0) -> str: ...


class File(FSNode):
    """A leaf. Has no children."""

    def __init__(self, name: str, size_bytes: int) -> None:
        self.name = name
        self._size = size_bytes

    def size(self) -> int:
        return self._size

    def render(self, indent: int = 0) -> str:
        return f"{' ' * indent}- {self.name} ({self._size} bytes)"


class Directory(FSNode):
    """A composite. Holds children (which may themselves be composites)."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._children: list[FSNode] = []

    def add(self, child: FSNode) -> "Directory":
        self._children.append(child)
        return self

    def size(self) -> int:
        # Delegate recursively — Composite's defining move.
        return sum(child.size() for child in self._children)

    def render(self, indent: int = 0) -> str:
        lines = [f"{' ' * indent}+ {self.name}/"]
        for child in self._children:
            lines.append(child.render(indent + 2))
        return "\n".join(lines)
