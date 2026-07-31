"""Chain of Responsibility — pass a request along a chain of handlers.

Each handler either processes the request or forwards it to the next
handler in the chain. Client code doesn't know which handler will end
up handling the request — that decision is made at run time by the chain
itself.

Classic use case: middleware pipelines (Django, Express), event bubbling
in GUIs, log-level dispatching, support-ticket escalation.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class SupportHandler(ABC):
    """Handler interface — every link in the chain implements this."""

    def __init__(self) -> None:
        self._next: SupportHandler | None = None

    def set_next(self, handler: "SupportHandler") -> "SupportHandler":
        """Return the *handler* so calls can be chained fluently."""
        self._next = handler
        return handler

    def handle(self, ticket: dict) -> str:
        """Try to handle; otherwise pass on."""
        if self.can_handle(ticket):
            return self._process(ticket)
        if self._next is not None:
            return self._next.handle(ticket)
        return f"UNHANDLED: {ticket}"

    @abstractmethod
    def can_handle(self, ticket: dict) -> bool: ...

    @abstractmethod
    def _process(self, ticket: dict) -> str: ...


class L1Support(SupportHandler):
    def can_handle(self, ticket: dict) -> bool:
        return ticket.get("severity", 0) <= 1

    def _process(self, ticket: dict) -> str:
        return f"L1 resolved: {ticket['title']}"


class L2Support(SupportHandler):
    def can_handle(self, ticket: dict) -> bool:
        return ticket.get("severity", 0) == 2

    def _process(self, ticket: dict) -> str:
        return f"L2 resolved: {ticket['title']}"


class L3Escalation(SupportHandler):
    def can_handle(self, ticket: dict) -> bool:
        return True  # last-resort handler: always accepts

    def _process(self, ticket: dict) -> str:
        return f"L3 escalated: {ticket['title']}"
