"""Real-time second-by-second transmission of a time-code frame."""
from __future__ import annotations

import logging
import time as _time
from datetime import datetime, timedelta, timezone
from typing import Union

from .carriers.base import Carrier
from .encoders.base import Symbol, TimeFrame
from .encoders.jjy import JJYEncoder, high_duration as jjy_high_duration
from .encoders.wwvb import WWVBEncoder, low_duration as wwvb_low_duration
from .time_sources.base import TimeSource

log = logging.getLogger(__name__)

Encoder = Union[WWVBEncoder, JJYEncoder]


class Transmitter:
    """Drives a Carrier from a stream of TimeFrames keyed off a TimeSource."""

    def __init__(self, encoder: Encoder, carrier: Carrier, time_source: TimeSource) -> None:
        self.encoder = encoder
        self.carrier = carrier
        self.time_source = time_source

    def _emit_second(self, symbol: Symbol, second_start_mono: float) -> None:
        """Drive a single second of the carrier per the protocol's polarity."""
        if isinstance(self.encoder, WWVBEncoder):
            low_dur = wwvb_low_duration(symbol)
            self.carrier.set_low()
            _sleep_until(second_start_mono + low_dur)
            self.carrier.set_high()
            _sleep_until(second_start_mono + 1.0)
        else:
            high_dur = jjy_high_duration(symbol)
            self.carrier.set_high()
            _sleep_until(second_start_mono + high_dur)
            self.carrier.set_low()
            _sleep_until(second_start_mono + 1.0)

    def run(self, duration_minutes: float | None = None) -> None:
        """Transmit until duration_minutes elapses (None = run forever)."""
        start_real = self.time_source.now()
        log.info(
            "Starting %s transmission on GPIO%d @ %d Hz (time source: %s, start UTC: %s)",
            self.encoder.name, self.carrier.gpio_pin, self.encoder.carrier_hz,
            self.time_source.name, start_real.isoformat(),
        )
        self.carrier.start()
        try:
            stop_at = (start_real + timedelta(minutes=duration_minutes)) if duration_minutes else None
            while True:
                now_utc = self.time_source.now()
                if stop_at and now_utc >= stop_at:
                    return
                next_minute = (now_utc.replace(second=0, microsecond=0)
                               + timedelta(minutes=1))
                wait = (next_minute - now_utc).total_seconds()
                log.debug("Waiting %.3fs for next minute boundary (%s)", wait, next_minute.isoformat())
                _time.sleep(max(0.0, wait - 0.01))
                while self.time_source.now() < next_minute:
                    _time.sleep(0.001)

                frame = self.encoder.encode(next_minute)
                minute_anchor_mono = _time.monotonic()
                log.info("TX minute %s", frame.minute_start.isoformat())
                for bit in frame.bits:
                    if stop_at and self.time_source.now() >= stop_at:
                        return
                    self._emit_second(bit.symbol, minute_anchor_mono + bit.second)
        finally:
            try:
                self.carrier.stop()
            finally:
                self.time_source.close()


def _sleep_until(target_mono: float) -> None:
    """Sleep until monotonic clock reaches target. Coarse sleep + spin."""
    remaining = target_mono - _time.monotonic()
    if remaining > 0.002:
        _time.sleep(remaining - 0.001)
    while _time.monotonic() < target_mono:
        pass
