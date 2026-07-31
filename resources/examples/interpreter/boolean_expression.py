"""Interpreter — a small language and an evaluator for it.

You define a grammar as a class hierarchy: each grammar rule is a class,
each class implements ``interpret(context)``. The AST built from those
classes evaluates itself when you call ``root.interpret(ctx)``.

Justified when the language is *small and stable* (regex-lite, config
expressions, rule engines). For anything bigger, use a real parser
generator or a bytecode VM.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


# ── A tiny boolean-expression language ───────────────────────────────


class Expr(ABC):
    """The abstract expression."""

    @abstractmethod
    def interpret(self, ctx: dict[str, bool]) -> bool:
        """Evaluate this node using variable values from ``ctx``."""


class Var(Expr):
    """Terminal — variable lookup."""

    def __init__(self, name: str) -> None:
        self.name = name

    def interpret(self, ctx: dict[str, bool]) -> bool:
        return ctx[self.name]


class Not(Expr):
    """Non-terminal — negation of a sub-expression."""

    def __init__(self, expr: Expr) -> None:
        self.expr = expr

    def interpret(self, ctx: dict[str, bool]) -> bool:
        return not self.expr.interpret(ctx)


class And(Expr):
    """Non-terminal — conjunction of two sub-expressions."""

    def __init__(self, left: Expr, right: Expr) -> None:
        self.left = left
        self.right = right

    def interpret(self, ctx: dict[str, bool]) -> bool:
        return self.left.interpret(ctx) and self.right.interpret(ctx)


class Or(Expr):
    """Non-terminal — disjunction of two sub-expressions."""

    def __init__(self, left: Expr, right: Expr) -> None:
        self.left = left
        self.right = right

    def interpret(self, ctx: dict[str, bool]) -> bool:
        return self.left.interpret(ctx) or self.right.interpret(ctx)


# ── Usage ────────────────────────────────────────────────────────────
#
#     tree = And(Var("a"), Or(Var("b"), Not(Var("c"))))
#     tree.interpret({"a": True, "b": False, "c": True})   # → False
