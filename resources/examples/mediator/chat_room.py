"""Mediator — centralise collaboration between a set of "colleague" objects.

Without Mediator, N colleagues need O(N²) direct references to each
other. With Mediator, each colleague only knows the mediator, and the
mediator routes messages. The colleagues get simpler; the mediator gets
more complex.

Classic use case: UI dialogs (buttons, checkboxes, text fields notifying
each other), chat rooms (users → room → all other users), air-traffic
control.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class ChatMediator(ABC):
    """The mediator interface — one method colleagues use to send messages."""

    @abstractmethod
    def broadcast(self, sender: object, message: str) -> None: ...

    @abstractmethod
    def register(self, user: object) -> None: ...


class ChatUser:
    """A colleague — knows only its mediator, never other colleagues."""

    def __init__(self, name: str, mediator: ChatMediator) -> None:
        self.name = name
        self._mediator = mediator
        self.received: list[str] = []
        mediator.register(self)

    def send(self, message: str) -> None:
        # Never sends directly to another user — always through the mediator.
        self._mediator.broadcast(self, message)

    def receive(self, sender: object, message: str) -> None:
        sender_name = getattr(sender, "name", "?")
        self.received.append(f"{sender_name}: {message}")


class ChatBot:
    """Another colleague — an auto-responder that only knows the mediator."""

    def __init__(self, name: str, mediator: ChatMediator) -> None:
        self.name = name
        self._mediator = mediator
        mediator.register(self)

    def send(self, message: str) -> None:
        self._mediator.broadcast(self, message)

    def receive(self, sender: object, message: str) -> None:
        # A tiny auto-response — again, only through the mediator.
        sender_name = getattr(sender, "name", "?")
        if "hello" in message.lower():
            self._mediator.broadcast(self, f"hi {sender_name}!")


class ChatRoom(ChatMediator):
    """A concrete mediator — the chat room routes every message to
    everyone except the sender."""

    def __init__(self) -> None:
        self._users: list[object] = []

    def register(self, user: object) -> None:
        self._users.append(user)

    def broadcast(self, sender: object, message: str) -> None:
        for user in self._users:
            if user is not sender:
                # Every colleague has a receive() method — duck typing.
                user.receive(sender, message)  # type: ignore[attr-defined]
