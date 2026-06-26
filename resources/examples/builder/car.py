"""Builder pattern — fluent step-by-step construction of an immutable value.

In Python, the Builder pattern is *often* unnecessary because keyword
arguments and dataclasses already solve the telescoping-constructor problem
(``Car(make="Ford", model="Focus", seats=5, gps=True)``).

Builder still justifies itself when you want:

* a **fluent** API (``Car.builder("Ford", "Focus").seats(5).gps(True).build()``),
* **staged** construction (some fields can only be set after others),
* **cross-field validation** at ``build()`` time,
* an **immutable** result (a frozen ``@dataclass``).

The example below ticks all four.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Car:
    """The immutable product. Constructed only through :class:`CarBuilder`."""

    make: str
    model: str
    seats: int
    has_gps: bool
    trip_computer: str

    @classmethod
    def builder(cls, make: str, model: str) -> "CarBuilder":
        return CarBuilder(make=make, model=model)


class CarBuilder:
    """Fluent builder for :class:`Car`."""

    def __init__(self, make: str, model: str) -> None:
        if not make or not make.strip():
            raise ValueError("make must not be blank")
        if not model or not model.strip():
            raise ValueError("model must not be blank")
        self._make = make
        self._model = model
        self._seats = 4
        self._has_gps = False
        self._trip_computer = "off"

    def seats(self, seats: int) -> "CarBuilder":
        self._seats = seats
        return self

    def gps(self, enabled: bool = True) -> "CarBuilder":
        self._has_gps = enabled
        return self

    def trip_computer(self, mode: str) -> "CarBuilder":
        self._trip_computer = mode
        return self

    def build(self) -> Car:
        if not 1 <= self._seats <= 9:
            raise ValueError(f"seats must be 1..9, got {self._seats}")
        return Car(
            make=self._make,
            model=self._model,
            seats=self._seats,
            has_gps=self._has_gps,
            trip_computer=self._trip_computer,
        )
