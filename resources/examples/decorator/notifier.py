"""Decorator (GoF) — wrap an object at runtime to add behaviour.

⚠️ Don't confuse with Python's ``@decorator`` *syntax*, which decorates
functions/classes at **definition** time. The GoF Decorator wraps *objects*
at **runtime**, and you can stack wrappers freely:

    notifier = SlackDecorator(SmsDecorator(EmailNotifier()))

Each wrapper does its own work and delegates to its wrappee.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Notifier(ABC):
    """The base abstraction every wrapper must satisfy."""

    @abstractmethod
    def send(self, message: str) -> list[str]:
        """Return a log of channels that were notified."""


class EmailNotifier(Notifier):
    """The 'core' notifier — sends e-mail and nothing else."""

    def send(self, message: str) -> list[str]:
        return [f"EMAIL: {message}"]


class NotifierDecorator(Notifier):
    """Base class for decorators. Holds a wrappee and forwards by default."""

    def __init__(self, wrappee: Notifier) -> None:
        self._wrappee = wrappee

    def send(self, message: str) -> list[str]:
        return self._wrappee.send(message)


class SmsDecorator(NotifierDecorator):
    def send(self, message: str) -> list[str]:
        log = self._wrappee.send(message)
        log.append(f"SMS: {message}")
        return log


class SlackDecorator(NotifierDecorator):
    def send(self, message: str) -> list[str]:
        log = self._wrappee.send(message)
        log.append(f"SLACK: {message}")
        return log
