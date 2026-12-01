"""Pure time rules. "now" is always passed in. Weeks are Monday dates in company time."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.core.config import COMPANY_TZ

WEEK = timedelta(days=7)


def company_today(now: datetime, tz: str = COMPANY_TZ) -> date:
    return now.astimezone(ZoneInfo(tz)).date()


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def current_week(now: datetime, tz: str = COMPANY_TZ) -> date:
    return week_start(company_today(now, tz))


def last_closed_week(now: datetime, tz: str = COMPANY_TZ) -> date:
    return current_week(now, tz) - WEEK


def last_13_weeks(now: datetime, tz: str = COMPANY_TZ) -> list[date]:
    cur = current_week(now, tz)

    return [cur - WEEK * i for i in range(12, -1, -1)]


def week_bounds_utc(week: date, tz: str = COMPANY_TZ) -> tuple[datetime, datetime]:
    """Half-open [Monday 00:00, next Monday 00:00) in company time, as UTC.
    Date arithmetic then convert, so a DST week is 167 or 169 hours, not 168."""

    z = ZoneInfo(tz)

    start = datetime.combine(week, time(), z)

    end = datetime.combine(week + WEEK, time(), z)

    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def quarter_of(d: date) -> str:
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"
