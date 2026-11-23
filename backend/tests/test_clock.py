import time
from datetime import datetime, timezone

import pytest

from app.core.clock import Clock

BASE = datetime(2026, 11, 11, 15, 0, tzinfo=timezone.utc)


def test_frozen_never_moves():
    c = Clock("frozen", BASE)
    time.sleep(0.05)
    assert c.now() == BASE


def test_live_advances_from_base():
    c = Clock("live", BASE)
    time.sleep(0.05)
    assert c.now() > BASE


def test_bad_mode_rejected():
    with pytest.raises(ValueError):
        Clock("nope", BASE)
