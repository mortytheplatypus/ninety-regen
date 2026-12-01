"""Pure business rules. Data in, value out; "now"/"today" are always passed in. No DB, no clock reads."""
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

from app.core.config import COMPANY_TZ
from app.rules.constants import (
    AT_LEAST, AT_MOST, BETWEEN, COMPLETE, EXACTLY, OFF_TRACK, ON_TRACK, PENDING, PERCENT_MAX, TODO_TARGET_PERCENT,
)
from app.rules.time import WEEK, current_week, last_closed_week, week_bounds_utc


def to_decimal(number) -> Decimal:
    return Decimal(str(number))


def round_half_up(number: Decimal, places: int = 0) -> Decimal:
    return number.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


# --- Measurables -----------------------------------------------------------

def measurable_status(goal: dict, value, week: date, now: datetime, tz: str = COMPANY_TZ) -> str:
    """on_track / off_track / pending. Boundaries are on track.
    No score: a closed week is off track, the current week is pending."""

    if value is None:
        if week < current_week(now, tz):
            return OFF_TRACK

        return PENDING

    score = to_decimal(value)

    goal_type = goal["type"]

    if goal_type == AT_LEAST:
        meets_goal = score >= to_decimal(goal["value"])
    elif goal_type == AT_MOST:
        meets_goal = score <= to_decimal(goal["value"])
    elif goal_type == EXACTLY:
        meets_goal = score == to_decimal(goal["value"])
    elif goal_type == BETWEEN:
        meets_goal = to_decimal(goal["min"]) <= score <= to_decimal(goal["max"])
    else:
        raise ValueError(f"unknown goal type {goal_type!r}")

    if meets_goal:
        return ON_TRACK

    return OFF_TRACK


# --- To-Dos ----------------------------------------------------------------

def todo_completion(todos: list[dict], week: date, tz: str = COMPANY_TZ) -> dict | None:
    """To-Dos due in `week` and done by the end of that week (company time). None if nothing is due."""

    _, week_end = week_bounds_utc(week, tz)

    due_this_week = [todo for todo in todos if week <= todo["due_date"] < week + WEEK]

    if not due_this_week:
        return None

    done_count = 0

    for todo in due_this_week:
        if todo["done_at"] is not None and todo["done_at"] < week_end:
            done_count += 1

    due_count = len(due_this_week)

    return {
        "due": due_count,
        "done": done_count,
        "rate_percent": int(round_half_up(Decimal(done_count) * PERCENT_MAX / due_count)),
        # Compare the exact ratio with 90%, not the rounded percent.
        "meets_target": done_count * PERCENT_MAX >= TODO_TARGET_PERCENT * due_count,
    }


def is_overdue(due_date: date, done_at: datetime | None, today: date) -> bool:
    return done_at is None and due_date < today


# --- Rocks -----------------------------------------------------------------

def rock_status(seeded_status: str, milestones: list[dict], today: date) -> str:
    if seeded_status == COMPLETE:
        return COMPLETE

    if seeded_status == OFF_TRACK:
        return OFF_TRACK

    for milestone in milestones:
        if not milestone["done"] and milestone["due_date"] < today:
            return OFF_TRACK

    return ON_TRACK


def rock_progress(seeded_status: str, milestones: list[dict]) -> int:
    if not milestones:
        if seeded_status == COMPLETE:
            return PERCENT_MAX

        return 0

    done_count = sum(1 for milestone in milestones if milestone["done"])

    return int(round_half_up(Decimal(done_count) * PERCENT_MAX / len(milestones)))


# --- Issues ----------------------------------------------------------------

def issue_order(issues: list[dict]) -> list[str]:
    """Unsolved issues: priority 5 down to 1, no priority last; oldest first; id as final tie-break."""

    unsolved = [issue for issue in issues if issue["solved_at"] is None]

    def sort_key(issue: dict):
        priority = issue["priority"] or 0  # no priority sorts after priority 1

        return (-priority, issue["created_at"], issue["id"])

    return [issue["id"] for issue in sorted(unsolved, key=sort_key)]


# --- Meetings --------------------------------------------------------------

def meeting_rating(ratings: list[int]) -> float | None:
    if not ratings:
        return None

    average = Decimal(sum(ratings)) / len(ratings)

    return float(round_half_up(average, places=1))


def meeting_summary(meeting: dict, measurables: list[dict], scores: dict, issues: list[dict],
                    todos: list[dict], tz: str = COMPANY_TZ) -> dict:
    """Derived from the meeting's own window. `scores` maps (measurable_id, week_start) -> value.
    The scorecard week is the last closed week relative to the meeting's START."""

    started_at = meeting["started_at"]

    ended_at = meeting["ended_at"]

    scorecard_week = last_closed_week(started_at, tz)

    def during_meeting(timestamp: datetime | None) -> bool:
        return timestamp is not None and started_at <= timestamp <= ended_at

    measurable_statuses = {}

    for measurable in measurables:
        score = scores.get((measurable["id"], scorecard_week))

        measurable_statuses[measurable["id"]] = measurable_status(
            measurable["goal"], score, scorecard_week, started_at, tz
        )

    return {
        "scorecard_week": scorecard_week,
        "measurable_status": measurable_statuses,
        "issues_solved": sorted(issue["id"] for issue in issues if during_meeting(issue["solved_at"])),
        "todos_created": sorted(todo["id"] for todo in todos if during_meeting(todo["created_at"])),
        "attendee_ids": sorted(meeting["attendee_ids"]),
        "rating": meeting_rating([rating["rating"] for rating in meeting["ratings"]]),
    }
