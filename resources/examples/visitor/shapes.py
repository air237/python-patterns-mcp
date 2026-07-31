"""Visitor — decouple new operations from a stable class hierarchy.

When you have a fixed set of node types (arithmetic AST, shape hierarchy,
XML tree) and you keep needing to add *new operations* over them, you
either edit every node class (breaks OCP) or use Visitor.

Each element exposes ``accept(visitor)``, which calls back into
``visitor.visit_<my-type>(self)``. New operations = new Visitor classes.
No node class changes.

Cost: adding a *new node type* is now expensive — every Visitor must gain
a new method. Visitor is the wrong choice when the class hierarchy
grows more often than the operation set.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


# ── Element hierarchy — stable ───────────────────────────────────────


class Shape(ABC):
    """Element interface — every element accepts a visitor."""

    @abstractmethod
    def accept(self, visitor: "ShapeVisitor") -> str: ...


class Circle(Shape):
    def __init__(self, radius: float) -> None:
        self.radius = radius

    def accept(self, visitor: "ShapeVisitor") -> str:
        return visitor.visit_circle(self)


class Square(Shape):
    def __init__(self, side: float) -> None:
        self.side = side

    def accept(self, visitor: "ShapeVisitor") -> str:
        return visitor.visit_square(self)


# ── Visitor hierarchy — grows freely ─────────────────────────────────


class ShapeVisitor(ABC):
    """Visitor interface — one visit_* method per concrete element."""

    @abstractmethod
    def visit_circle(self, shape: Circle) -> str: ...

    @abstractmethod
    def visit_square(self, shape: Square) -> str: ...


class PrintVisitor(ShapeVisitor):
    def visit_circle(self, shape: Circle) -> str:
        return f"Circle(r={shape.radius})"

    def visit_square(self, shape: Square) -> str:
        return f"Square(s={shape.side})"


class AreaVisitor(ShapeVisitor):
    def visit_circle(self, shape: Circle) -> str:
        return f"{3.14159 * shape.radius ** 2:.4f}"

    def visit_square(self, shape: Square) -> str:
        return f"{shape.side ** 2}"
