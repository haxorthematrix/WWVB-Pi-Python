from datetime import datetime, timezone, timedelta

from wwvb_pi.time_sources.manual import ManualTimeSource


def test_advances_with_monotonic_clock():
    start = datetime(2026, 5, 20, 13, 45, 0, tzinfo=timezone.utc)
    src = ManualTimeSource(start)
    t1 = src.now()
    assert t1 >= start
    assert t1 - start < timedelta(seconds=1)


def test_iso_parse_no_tz_defaults_utc():
    src = ManualTimeSource.from_string("2026-05-20T13:45:00")
    assert src._start_utc.tzinfo == timezone.utc


def test_iso_parse_z_suffix():
    src = ManualTimeSource.from_string("2026-05-20T13:45:00Z")
    assert src._start_utc == datetime(2026, 5, 20, 13, 45, tzinfo=timezone.utc)
