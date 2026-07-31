"""Bridge — separate an abstraction from its implementation so both can vary.

Classic use case: a device (TV, radio) and a remote (basic, advanced).
Without Bridge you'd get a cartesian-product class explosion:
``BasicTVRemote``, ``AdvancedTVRemote``, ``BasicRadioRemote``, …
With Bridge, ``Remote`` (abstraction) holds a ``Device`` (implementation),
and each side varies independently.

The trick: the abstraction *always* delegates to a private
implementation, never subclasses the implementation. Composition, not
inheritance.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


# ── Implementation side ──────────────────────────────────────────────


class Device(ABC):
    """The implementation interface."""

    @abstractmethod
    def is_enabled(self) -> bool: ...

    @abstractmethod
    def enable(self) -> None: ...

    @abstractmethod
    def disable(self) -> None: ...


class TV(Device):
    def __init__(self) -> None:
        self._on = False

    def is_enabled(self) -> bool:
        return self._on

    def enable(self) -> None:
        self._on = True

    def disable(self) -> None:
        self._on = False


class Radio(Device):
    def __init__(self) -> None:
        self._on = False

    def is_enabled(self) -> bool:
        return self._on

    def enable(self) -> None:
        self._on = True

    def disable(self) -> None:
        self._on = False


# ── Abstraction side ─────────────────────────────────────────────────


class Remote:
    """The abstraction — always holds a Device via composition."""

    def __init__(self, device: Device) -> None:
        self._device = device

    def toggle_power(self) -> None:
        if self._device.is_enabled():
            self._device.disable()
        else:
            self._device.enable()


class AdvancedRemote(Remote):
    """A refined abstraction — adds mute() but still delegates to the device."""

    def mute(self) -> None:
        self._device.disable()
