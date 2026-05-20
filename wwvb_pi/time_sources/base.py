"""TimeSource interface — anything that can tell us "now in UTC"."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime


class TimeSource(ABC):
    name: str = "abstract"

    @abstractmethod
    def now(self) -> datetime:
        """Return current UTC time as a timezone-aware datetime."""

    def close(self) -> None:
        """Release any held resources (serial ports, etc.)."""
