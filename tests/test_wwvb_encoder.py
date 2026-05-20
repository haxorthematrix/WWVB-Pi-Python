"""Unit tests for the WWVB encoder."""
from datetime import datetime, timezone

import pytest

from wwvb_pi.encoders.base import Symbol
from wwvb_pi.encoders.wwvb import WWVBEncoder, low_duration


def test_frame_length():
    enc = WWVBEncoder()
    f = enc.encode(datetime(2026, 5, 20, 13, 45, tzinfo=timezone.utc))
    assert len(f.bits) == 60


def test_markers_in_fixed_positions():
    enc = WWVBEncoder()
    f = enc.encode(datetime(2026, 5, 20, 13, 45, tzinfo=timezone.utc))
    for pos in (0, 9, 19, 29, 39, 49, 59):
        assert f.bits[pos].symbol == Symbol.MARKER, f"position {pos} should be marker"


def test_minutes_encoded_bcd():
    enc = WWVBEncoder()
    f = enc.encode(datetime(2026, 5, 20, 13, 45, tzinfo=timezone.utc))
    syms = [b.symbol for b in f.bits]
    assert syms[1:4] == [Symbol.ONE, Symbol.ZERO, Symbol.ZERO]
    assert syms[5:9] == [Symbol.ZERO, Symbol.ONE, Symbol.ZERO, Symbol.ONE]


def test_hours_encoded_bcd():
    enc = WWVBEncoder()
    f = enc.encode(datetime(2026, 5, 20, 13, 45, tzinfo=timezone.utc))
    syms = [b.symbol for b in f.bits]
    assert syms[12:14] == [Symbol.ZERO, Symbol.ONE]
    assert syms[15:19] == [Symbol.ZERO, Symbol.ZERO, Symbol.ONE, Symbol.ONE]


def test_dst_bits():
    on = WWVBEncoder(dst_in_effect=True).encode(
        datetime(2026, 7, 4, 12, 0, tzinfo=timezone.utc)
    )
    off = WWVBEncoder(dst_in_effect=False).encode(
        datetime(2026, 1, 4, 12, 0, tzinfo=timezone.utc)
    )
    assert (on.bits[52].symbol, on.bits[53].symbol) == (Symbol.ONE, Symbol.ONE)
    assert (off.bits[52].symbol, off.bits[53].symbol) == (Symbol.ZERO, Symbol.ZERO)


def test_low_durations():
    assert low_duration(Symbol.ZERO) == 0.2
    assert low_duration(Symbol.ONE) == 0.5
    assert low_duration(Symbol.MARKER) == 0.8


def test_rejects_naive_datetime():
    enc = WWVBEncoder()
    with pytest.raises(ValueError):
        enc.encode(datetime(2026, 1, 1, 0, 0))
