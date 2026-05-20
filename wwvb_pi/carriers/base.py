"""Carrier abstraction — turn the configured carrier on or off (high/low AM)."""
from __future__ import annotations

from abc import ABC, abstractmethod


class Carrier(ABC):
    name: str = "abstract"
    gpio_pin: int
    frequency_hz: int

    @abstractmethod
    def start(self) -> None:
        """Begin emitting the carrier at full amplitude."""

    @abstractmethod
    def set_high(self) -> None:
        """Switch to full-power (logical "high" amplitude) carrier."""

    @abstractmethod
    def set_low(self) -> None:
        """Switch to reduced-power ("low" amplitude) carrier.

        For a single-pin GPCLK setup this stops the clock, which is a 100 %
        reduction rather than the -17 dB the real station uses. Clocks within
        a few meters of the GPIO still pick it up. See docs/protocols.md for
        the two-pin "true AM" wiring that uses an external attenuator.
        """

    @abstractmethod
    def stop(self) -> None:
        """Stop the carrier and release any held resources."""

    def __enter__(self) -> "Carrier":
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()
