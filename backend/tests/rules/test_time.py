from datetime import date, datetime, timezone

from app.rules.time import (
    company_today, current_week, last_13_weeks, last_closed_week, quarter_of, week_bounds_utc,
)

NOW = datetime(2026, 11, 11, 15, 0, tzinfo=timezone.utc)


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


def test_default_now():
    assert company_today(NOW) == date(2026, 11, 11)
    assert current_week(NOW) == date(2026, 11, 9)
    assert last_closed_week(NOW) == date(2026, 11, 2)


def test_13_weeks():
    w = last_13_weeks(NOW)
    assert len(w) == 13 and w[0] == date(2026, 8, 17) and w[-1] == date(2026, 11, 9)


def test_monday_midnight_boundary_uses_company_time():
    # Sun Nov 8 23:59 Chicago (UTC-6) is still the Nov 2 week; 00:00 Monday starts Nov 9
    assert current_week(utc(2026, 11, 9, 5, 59)) == date(2026, 11, 2)
    assert current_week(utc(2026, 11, 9, 6, 0)) == date(2026, 11, 9)


def test_dst_week_is_169_hours():
    start, end = week_bounds_utc(date(2026, 10, 26))
    assert start == utc(2026, 10, 26, 5)  # CDT, UTC-5
    assert end == utc(2026, 11, 2, 6)  # CST, UTC-6
    assert (end - start).total_seconds() == 169 * 3600


def test_normal_weeks_around_dst():
    assert week_bounds_utc(date(2026, 10, 19))[1] == utc(2026, 10, 26, 5)
    assert week_bounds_utc(date(2026, 11, 2))[0] == utc(2026, 11, 2, 6)


def test_week_list_shifts_with_now():
    assert last_13_weeks(utc(2026, 11, 18, 15))[-1] == date(2026, 11, 16)


def test_quarter():
    assert quarter_of(date(2026, 11, 11)) == "2026-Q4"
    assert quarter_of(date(2026, 10, 1)) == "2026-Q4"
    assert quarter_of(date(2026, 9, 30)) == "2026-Q3"
    assert quarter_of(date(2026, 1, 1)) == "2026-Q1"
