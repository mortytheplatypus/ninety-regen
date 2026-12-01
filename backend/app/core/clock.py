import time
from datetime import datetime, timedelta

from app.core.config import APP_CLOCK, APP_NOW


class Clock:
    """The only source of "now". frozen: always base. live: base + seconds since start."""

    def __init__(self, mode: str, base: datetime):
        if mode not in ("frozen", "live"):
            raise ValueError(f"APP_CLOCK must be 'frozen' or 'live', got {mode!r}")

        self.mode, self.base, self._t0 = mode, base, time.monotonic()

    def now(self) -> datetime:
        if self.mode == "frozen":
            return self.base

        return self.base + timedelta(seconds=time.monotonic() - self._t0)


clock = Clock(APP_CLOCK, APP_NOW)
