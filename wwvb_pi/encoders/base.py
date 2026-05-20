"""Shared encoding primitives for WWVB and JJY."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum


class Symbol(Enum):
    """One-second symbols common to WWVB and JJY time codes.

    Carrier behavior per protocol is applied by the modulator — the encoder
    only emits the abstract symbol per second.
    """
    ZERO = "0"
    ONE = "1"
    MARKER = "M"


@dataclass(frozen=True)
class Bit:
    """A single second of the broadcast: the symbol and which UTC second it belongs to."""
    second: int
    symbol: Symbol


@dataclass(frozen=True)
class TimeFrame:
    """A 60-second time-code frame for a specific minute."""
    minute_start: datetime
    bits: tuple[Bit, ...]

    def __post_init__(self) -> None:
        if len(self.bits) != 60:
            raise ValueError(f"frame must have 60 bits, got {len(self.bits)}")
        if self.minute_start.tzinfo is None:
            raise ValueError("minute_start must be timezone-aware")


def bcd(value: int, widths: tuple[int, ...]) -> list[Symbol]:
    """Encode `value` as BCD using the given bit widths (MSB first).

    `widths` is a tuple of bit widths per BCD digit, MSB-digit first.
    Returns a flat list of ZERO/ONE symbols.
    """
    digits = []
    remaining = value
    for w in reversed(widths):
        digit_max = (1 << w) - 1
        digit = remaining % 10
        remaining //= 10
        if digit > digit_max:
            raise ValueError(f"digit {digit} does not fit in {w} bits")
        digits.append((digit, w))
    digits.reverse()

    out: list[Symbol] = []
    for digit, w in digits:
        for i in range(w - 1, -1, -1):
            out.append(Symbol.ONE if (digit >> i) & 1 else Symbol.ZERO)
    return out


def day_of_year(dt: datetime) -> int:
    return dt.timetuple().tm_yday


def is_leap_year(year: int) -> bool:
    return (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    return dt.astimezone(timezone.utc)
