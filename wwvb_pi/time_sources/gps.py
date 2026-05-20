"""GPS NMEA time source. Optional dependency on pyserial + pynmea2.

Reads $GPRMC / $GNRMC sentences from a serial GPS module and uses the
fix's UTC date+time. While no fix is available, falls back to system clock
but reports as stale.
"""
from __future__ import annotations

import threading
from datetime import datetime, timezone
from typing import Optional

from .base import TimeSource
from .system import SystemTimeSource


class GPSTimeSource(TimeSource):
    name = "gps"

    def __init__(
        self,
        port: str = "/dev/ttyAMA0",
        baud: int = 9600,
        fallback: Optional[TimeSource] = None,
    ) -> None:
        try:
            import serial  # type: ignore
            import pynmea2  # type: ignore
        except ImportError as e:
            raise ImportError(
                "GPS time source needs `pyserial` and `pynmea2`. "
                "Install with: pip install pyserial pynmea2"
            ) from e
        self._serial_mod = serial
        self._nmea_mod = pynmea2
        self._ser = serial.Serial(port, baud, timeout=1)
        self._fallback = fallback or SystemTimeSource()
        self._lock = threading.Lock()
        self._last_fix_utc: Optional[datetime] = None
        self._last_fix_mono: Optional[float] = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._reader, name="gps-reader", daemon=True)
        self._thread.start()

    def _reader(self) -> None:
        import time as _time
        while not self._stop.is_set():
            try:
                line = self._ser.readline().decode("ascii", errors="ignore").strip()
                if not line.startswith("$"):
                    continue
                try:
                    msg = self._nmea_mod.parse(line)
                except Exception:
                    continue
                if getattr(msg, "datestamp", None) and getattr(msg, "timestamp", None):
                    status = getattr(msg, "status", "A")
                    if status != "A":
                        continue
                    dt = datetime.combine(msg.datestamp, msg.timestamp, tzinfo=timezone.utc)
                    with self._lock:
                        self._last_fix_utc = dt
                        self._last_fix_mono = _time.monotonic()
            except Exception:
                continue

    def now(self) -> datetime:
        import time as _time
        with self._lock:
            fix = self._last_fix_utc
            mono = self._last_fix_mono
        if fix is None or mono is None:
            return self._fallback.now()
        elapsed = _time.monotonic() - mono
        if elapsed > 30:
            return self._fallback.now()
        from datetime import timedelta
        return fix + timedelta(seconds=elapsed)

    def close(self) -> None:
        self._stop.set()
        try:
            self._ser.close()
        except Exception:
            pass
