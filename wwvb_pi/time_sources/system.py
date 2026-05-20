"""System clock time source (relies on NTP being already configured)."""
from __future__ import annotations

from datetime import datetime, timezone

from .base import TimeSource


class SystemTimeSource(TimeSource):
    name = "system"

    def now(self) -> datetime:
        return datetime.now(timezone.utc)
