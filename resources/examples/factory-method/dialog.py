"""Factory Method — defer the choice of concrete class to a subclass.

The classic recipe: an abstract ``Dialog`` declares a ``Button``-creating
factory method; concrete dialogs (Windows / HTML) instantiate the concrete
button. Client code calls ``dialog.render()`` and never knows which button
type it got.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Button(ABC):
    """The product type."""

    @abstractmethod
    def render(self) -> str: ...

    @abstractmethod
    def on_click(self) -> str: ...


class WindowsButton(Button):
    def render(self) -> str:
        return "[Windows-style button]"

    def on_click(self) -> str:
        return "Windows click handler"


class HtmlButton(Button):
    def render(self) -> str:
        return "<button>OK</button>"

    def on_click(self) -> str:
        return "onclick=\"submit()\""


class Dialog(ABC):
    """The creator. Encapsulates the algorithm; subclasses inject the button."""

    @abstractmethod
    def create_button(self) -> Button:
        """The factory method. Subclasses pick the concrete product."""

    def render(self) -> str:
        button = self.create_button()
        return f"<dialog>\n  {button.render()}\n  // {button.on_click()}\n</dialog>"


class WindowsDialog(Dialog):
    def create_button(self) -> Button:
        return WindowsButton()


class HtmlDialog(Dialog):
    def create_button(self) -> Button:
        return HtmlButton()
