"""JJY time-code encoder.

JJY is broadcast from two transmitters in Japan:
    JJY40 — Mt. Otakadoya  (40 kHz)
    JJY60 — Mt. Hagane     (60 kHz)

Like WWVB, the time code is one bit per second, 60 bits per minute. Unlike
WWVB, the carrier starts HIGH each second and drops LOW; the duration of
the HIGH portion encodes the symbol:

    ZERO   = 0.8 s full + 0.2 s reduced
    ONE    = 0.5 s full + 0.5 s reduced
    MARKER = 0.2 s full + 0.8 s reduced   (also called "P")

Frame uses JST (UTC+9). Layout (positions 0..59):
    00       marker (M)
    01-03    min tens (3 bits)
    04       0
    05-08    min units (4 bits)
    09       P1
    10-11    0
    12-13    hour tens (2 bits)
    14       0
    15-18    hour units (4 bits)
    19       P2
    20-21    0
    22-23    day-of-year hundreds (2 bits)
    24       0
    25-28    DoY tens (4 bits)
    29       P3
    30-33    DoY units (4 bits)
    34-35    0
    36-37    parity (PA1 = hour parity, PA2 = minute parity)
    38       0  (or SU1, summer time bit — JJY: always 0)
    39       P4
    40       0  (SU2, always 0)
    41-44    year tens (4 bits)
    45-48    year units (4 bits)
    49       P5
    50-52    day-of-week (3 bits, Sunday = 0)
    53-54    leap-second info (00 = no leap)
    55-58    0
    59       P0 (marker)
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal

from .base import Bit, Symbol, TimeFrame, bcd, day_of_year, ensure_utc


JST = timezone(timedelta(hours=9))


class JJYEncoder:
    """Produces 60-bit JJY frames for a given UTC minute.

    `band` selects the carrier frequency:
        "40" -> 40 kHz  (Otakadoya, eastern Japan)
        "60" -> 60 kHz  (Hagane, western Japan)
    """

    name = "JJY"

    def __init__(self, band: Literal["40", "60"] = "40") -> None:
        if band not in ("40", "60"):
            raise ValueError("JJY band must be '40' or '60'")
        self.band = band
        self.carrier_hz = 40_000 if band == "40" else 60_000

    def encode(self, dt: datetime) -> TimeFrame:
        local = ensure_utc(dt).astimezone(JST).replace(second=0, microsecond=0)
        symbols: list[Symbol] = [Symbol.ZERO] * 60

        symbols[0] = Symbol.MARKER

        m = bcd(local.minute, (3, 4))
        symbols[1:4] = m[0:3]
        symbols[4] = Symbol.ZERO
        symbols[5:9] = m[3:7]
        symbols[9] = Symbol.MARKER

        symbols[10] = Symbol.ZERO
        symbols[11] = Symbol.ZERO
        h = bcd(local.hour, (2, 4))
        symbols[12:14] = h[0:2]
        symbols[14] = Symbol.ZERO
        symbols[15:19] = h[2:6]
        symbols[19] = Symbol.MARKER

        symbols[20] = Symbol.ZERO
        symbols[21] = Symbol.ZERO
        doy = day_of_year(local)
        d = bcd(doy, (2, 4, 4))
        symbols[22:24] = d[0:2]
        symbols[24] = Symbol.ZERO
        symbols[25:29] = d[2:6]
        symbols[29] = Symbol.MARKER
        symbols[30:34] = d[6:10]
        symbols[34] = Symbol.ZERO
        symbols[35] = Symbol.ZERO

        pa1 = _parity(symbols[12:14] + symbols[15:19])
        pa2 = _parity(symbols[1:4] + symbols[5:9])
        symbols[36] = pa1
        symbols[37] = pa2
        symbols[38] = Symbol.ZERO
        symbols[39] = Symbol.MARKER

        symbols[40] = Symbol.ZERO
        y = bcd(local.year % 100, (4, 4))
        symbols[41:45] = y[0:4]
        symbols[45:49] = y[4:8]
        symbols[49] = Symbol.MARKER

        dow = (local.weekday() + 1) % 7
        dow_bits = bcd(dow, (3,))
        symbols[50:53] = dow_bits
        symbols[53] = Symbol.ZERO
        symbols[54] = Symbol.ZERO
        symbols[55:59] = [Symbol.ZERO] * 4
        symbols[59] = Symbol.MARKER

        bits = tuple(Bit(second=i, symbol=s) for i, s in enumerate(symbols))
        return TimeFrame(minute_start=local.astimezone(timezone.utc), bits=bits)


def _parity(symbols: list[Symbol]) -> Symbol:
    ones = sum(1 for s in symbols if s == Symbol.ONE)
    return Symbol.ONE if (ones % 2) else Symbol.ZERO


def high_duration(symbol: Symbol) -> float:
    """How long (seconds) the JJY carrier is at full power for this symbol."""
    return {Symbol.ZERO: 0.8, Symbol.ONE: 0.5, Symbol.MARKER: 0.2}[symbol]
