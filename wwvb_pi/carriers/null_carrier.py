"""No-op carrier for testing on a development machine without GPIO."""
from __future__ import annotations

import logging

from .base import Carrier

log = logging.getLogger(__name__)


class NullCarrier(Carrier):
    name = "null"

    def __init__(self, gpio_pin: int = 4, frequency_hz: int = 60_000) -> None:
        self.gpio_pin = gpio_pin
        self.frequency_hz = frequency_hz
        self.events: list[tuple[float, str]] = []

    def _log(self, what: str) -> None:
        import time as _time
        self.events.append((_time.monotonic(), what))
        log.debug("NullCarrier %s on GPIO%d @ %d Hz", what, self.gpio_pin, self.frequency_hz)

    def start(self) -> None: self._log("start")
    def set_high(self) -> None: self._log("high")
    def set_low(self) -> None: self._log("low")
    def stop(self) -> None: self._log("stop")
