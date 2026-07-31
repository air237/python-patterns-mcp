"""Abstract Factory — a family of related factory methods on one class.

Where Factory Method has *one* creator producing *one* product, Abstract
Factory has *one* factory producing a coordinated *family* of products
(e.g. a whole GUI toolkit: Button + Checkbox + Menu, all in a consistent
style — Windows-family or macOS-family, never mixed).

Concrete factories guarantee the family stays coherent.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


# ── The product interfaces ────────────────────────────────────────────


class Button(ABC):
    @abstractmethod
    def paint(self) -> str: ...


class Checkbox(ABC):
    @abstractmethod
    def paint(self) -> str: ...


# ── Concrete Windows-family products ──────────────────────────────────


class WinButton(Button):
    def paint(self) -> str:
        return "[Windows-styled button]"


class WinCheckbox(Checkbox):
    def paint(self) -> str:
        return "[Windows-styled checkbox]"


# ── Concrete Mac-family products ──────────────────────────────────────


class MacButton(Button):
    def paint(self) -> str:
        return "(macOS-styled button)"


class MacCheckbox(Checkbox):
    def paint(self) -> str:
        return "(macOS-styled checkbox)"


# ── The abstract factory ──────────────────────────────────────────────


class GUIFactory(ABC):
    """Produces a coherent family of widgets — a whole toolkit at once."""

    @abstractmethod
    def create_button(self) -> Button: ...

    @abstractmethod
    def create_checkbox(self) -> Checkbox: ...


class WinFactory(GUIFactory):
    def create_button(self) -> Button:
        return WinButton()

    def create_checkbox(self) -> Checkbox:
        return WinCheckbox()


class MacFactory(GUIFactory):
    def create_button(self) -> Button:
        return MacButton()

    def create_checkbox(self) -> Checkbox:
        return MacCheckbox()


# ── Client code ───────────────────────────────────────────────────────


def render_app(factory: GUIFactory) -> str:
    """Never mentions Win/Mac by name — the factory guarantees consistency."""
    return factory.create_button().paint() + " + " + factory.create_checkbox().paint()
