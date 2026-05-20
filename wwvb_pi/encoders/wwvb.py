"""WWVB time-code encoder.

WWVB broadcasts on 60 kHz from Fort Collins, Colorado. Each minute is a
60-bit frame, one bit per second, position 0 starting on the new minute.

Bit symbol -> carrier behavior (AM, -17 dB during the "reduced" interval):
    ZERO   = 0.2 s reduced + 0.8 s full
    ONE    = 0.5 s reduced + 0.5 s full
    MARKER = 0.8 s reduced + 0.2 s full

Frame layout (UTC reference time):
    00       marker
    01-08    minutes (BCD: 40 20 10 _ 8 4 2 1)   pos 4 = 0
    09       marker
    10-18    hours   (BCD: _ _ 20 10 _ 8 4 2 1)  pos 10,11,14 = 0
    19       marker
    20-33    day of year (BCD)
    29       marker
    34       0
    35-37    UT1 sign / value (we transmit DUT1 = 0)
    38       0
    39       marker
    40-48    year low two digits (BCD)
    49       marker
    50       leap-year indicator (1 if current year is leap)
    51       leap-second indicator (we transmit 0)
    52-53    DST status (00 = no DST in effect, 11 = DST in effect)
    54       0
    55-58    reserved (0)
    59       marker
"""
from __future__ import annotations

from datetime import datetime, timezone

from .base import Bit, Symbol, TimeFrame, bcd, day_of_year, ensure_utc, is_leap_year


class WWVBEncoder:
    """Produces 60-bit WWVB frames for a given UTC minute."""

    name = "WWVB"
    carrier_hz = 60_000

    def __init__(self, dst_in_effect: bool = False, dut1: float = 0.0) -> None:
        if not -0.9 <= dut1 <= 0.9:
            raise ValueError("DUT1 must be in [-0.9, +0.9] seconds")
        self.dst_in_effect = dst_in_effect
        self.dut1 = dut1

    def encode(self, dt: datetime) -> TimeFrame:
        dt = ensure_utc(dt).replace(second=0, microsecond=0)
        symbols: list[Symbol] = [Symbol.ZERO] * 60

        symbols[0] = Symbol.MARKER

        m = bcd(dt.minute, (3, 4))
        symbols[1:4] = m[0:3]
        symbols[4] = Symbol.ZERO
        symbols[5:9] = m[3:7]
        symbols[9] = Symbol.MARKER

        h = bcd(dt.hour, (2, 4))
        symbols[10] = Symbol.ZERO
        symbols[11] = Symbol.ZERO
        symbols[12:14] = h[0:2]
        symbols[14] = Symbol.ZERO
        symbols[15:19] = h[2:6]
        symbols[19] = Symbol.MARKER

        doy = day_of_year(dt)
        d = bcd(doy, (2, 4, 4))
        symbols[20:22] = d[0:2]
        symbols[22] = Symbol.ZERO
        symbols[23:27] = d[2:6]
        symbols[27] = Symbol.ZERO
        symbols[28:30] = d[6:8]
        symbols[29] = Symbol.MARKER
        symbols[30:34] = d[8:12] if len(d) >= 12 else [Symbol.ZERO] * 4

        symbols[34] = Symbol.ZERO
        sign_bits, mag = self._dut1_bits(self.dut1)
        symbols[35] = sign_bits[0]
        symbols[36] = sign_bits[1]
        symbols[37] = sign_bits[2]
        symbols[38] = Symbol.ZERO
        symbols[39] = Symbol.MARKER

        y = bcd(dt.year % 100, (4, 4))
        symbols[40:44] = y[0:4]
        symbols[44] = Symbol.ZERO
        symbols[45:49] = y[4:8]
        symbols[49] = Symbol.MARKER

        symbols[50] = Symbol.ONE if is_leap_year(dt.year) else Symbol.ZERO
        symbols[51] = Symbol.ZERO
        if self.dst_in_effect:
            symbols[52] = Symbol.ONE
            symbols[53] = Symbol.ONE
        else:
            symbols[52] = Symbol.ZERO
            symbols[53] = Symbol.ZERO
        symbols[54:59] = [Symbol.ZERO] * 5
        symbols[59] = Symbol.MARKER

        bits = tuple(Bit(second=i, symbol=s) for i, s in enumerate(symbols))
        return TimeFrame(minute_start=dt, bits=bits)

    @staticmethod
    def _dut1_bits(dut1: float) -> tuple[list[Symbol], int]:
        """Return (sign-pattern symbols for positions 35-37, magnitude tenths).

        Positive DUT1 -> pattern (1,0,1).  Negative -> (1,1,0).  Zero -> all 0.
        """
        if dut1 > 0:
            sign = [Symbol.ONE, Symbol.ZERO, Symbol.ONE]
        elif dut1 < 0:
            sign = [Symbol.ONE, Symbol.ONE, Symbol.ZERO]
        else:
            sign = [Symbol.ZERO, Symbol.ZERO, Symbol.ZERO]
        return sign, int(round(abs(dut1) * 10))


def low_duration(symbol: Symbol) -> float:
    """How long (seconds) the WWVB carrier is at reduced power for this symbol."""
    return {Symbol.ZERO: 0.2, Symbol.ONE: 0.5, Symbol.MARKER: 0.8}[symbol]
