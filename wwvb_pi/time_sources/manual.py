"""Manual time source — caller supplies a starting UTC datetime and we
extrapolate from a monotonic clock so seconds keep advancing."""
from __future__ import annotations

import time as _time
from datetime import datetime, timedelta, timezone

from .base import TimeSource


class ManualTimeSource(TimeSource):
    name = "manual"

    def __init__(self, start: datetime) -> None:
        if start.tzinfo is None:
            raise ValueError("manual start time must be timezone-aware")
        self._start_utc = start.astimezone(timezone.utc)
        self._mono_anchor = _time.monotonic()

    def now(self) -> datetime:
        elapsed = _time.monotonic() - self._mono_anchor
        return self._start_utc + timedelta(seconds=elapsed)

    @classmethod
    def from_string(cls, text: str) -> "ManualTimeSource":
        """Accept ISO-8601. If no tzinfo present, assume UTC."""
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return cls(dt)
