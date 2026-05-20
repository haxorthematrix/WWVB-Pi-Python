"""Unit tests for the JJY encoder."""
from datetime import datetime, timezone

import pytest

from wwvb_pi.encoders.base import Symbol
from wwvb_pi.encoders.jjy import JJYEncoder, high_duration


def test_frame_length():
    enc = JJYEncoder(band="40")
    f = enc.encode(datetime(2026, 5, 20, 0, 0, tzinfo=timezone.utc))
    assert len(f.bits) == 60


def test_markers():
    f = JJYEncoder().encode(datetime(2026, 5, 20, 0, 0, tzinfo=timezone.utc))
    for pos in (0, 9, 19, 29, 39, 49, 59):
        assert f.bits[pos].symbol == Symbol.MARKER


def test_jjy40_vs_jjy60_frequency():
    assert JJYEncoder(band="40").carrier_hz == 40_000
    assert JJYEncoder(band="60").carrier_hz == 60_000


def test_high_durations():
    assert high_duration(Symbol.ZERO) == 0.8
    assert high_duration(Symbol.ONE) == 0.5
    assert high_duration(Symbol.MARKER) == 0.2


def test_band_validation():
    with pytest.raises(ValueError):
        JJYEncoder(band="50")
