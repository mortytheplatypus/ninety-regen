from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.rules.business import (
    round_half_up, is_overdue, issue_order, measurable_status, meeting_rating, meeting_summary,
    rock_progress, rock_status, todo_completion,
)

NOW = datetime(2026, 11, 11, 15, 0, tzinfo=timezone.utc)
TODAY = date(2026, 11, 11)
CLOSED, CURRENT = date(2026, 11, 2), date(2026, 11, 9)


def status(goal, v, week=CLOSED):
    return measurable_status(goal, v, week, NOW)


def test_goal_boundaries():
    assert status({"type": "at_least", "value": 10}, 10) == "on_track"
    assert status({"type": "at_least", "value": 10}, 9.99) == "off_track"
    assert status({"type": "at_most", "value": 3.0}, 3.0) == "on_track"
    assert status({"type": "at_most", "value": 3.0}, 3.1) == "off_track"
    b = {"type": "between", "min": 2.0, "max": 4.0}
    assert [status(b, v) for v in (2.0, 4.0, 4.5, 1.9)] == ["on_track", "on_track", "off_track", "off_track"]
    assert status({"type": "exactly", "value": 1}, 1) == "on_track"
    assert status({"type": "exactly", "value": 1}, 2) == "off_track"


def test_missing_score():
    g = {"type": "at_least", "value": 1}
    assert status(g, None, CLOSED) == "off_track"
    assert status(g, None, CURRENT) == "pending"


def test_seed_measurables(seed):
    ms, sc = {m["id"]: m for m in seed["measurables"]}, seed["score_map"]

    def st(mid, wk):
        return measurable_status(ms[mid]["goal"], sc.get((mid, wk)), wk, NOW)

    assert st("m5", date(2026, 10, 19)) == "off_track"
    assert st("m5", date(2026, 11, 2)) == "off_track"
    assert st("m5", date(2026, 11, 9)) == "on_track"
    assert st("m1", date(2026, 11, 9)) == "pending"


def test_half_up():
    assert round_half_up(Decimal("12.5")) == 13
    assert round_half_up(Decimal("0.5")) == 1
    assert round_half_up(Decimal("8.25"), 1) == Decimal("8.3")


def team_todos(seed, team):
    return [t for t in seed["todos"] if t["team_id"] == team]


def test_todo_completion(seed):
    lead = team_todos(seed, "team_lead")
    assert todo_completion(lead, date(2026, 11, 2)) == {"due": 10, "done": 9, "rate_percent": 90, "meets_target": True}
    assert todo_completion(lead, date(2026, 10, 26)) == {"due": 3, "done": 2, "rate_percent": 67, "meets_target": False}
    assert todo_completion(team_todos(seed, "team_ops"), CLOSED) == {"due": 1, "done": 1, "rate_percent": 100, "meets_target": True}
    assert todo_completion(team_todos(seed, "team_sales"), CURRENT) == {"due": 1, "done": 0, "rate_percent": 0, "meets_target": False}
    assert todo_completion(lead, date(2020, 1, 6)) is None


def test_target_uses_exact_ratio():
    d = date(2026, 11, 2)
    done = datetime(2026, 11, 3, tzinfo=timezone.utc)
    todos = [{"due_date": d, "done_at": done if i < 179 else None} for i in range(200)]
    r = todo_completion(todos, d)  # 89.5% rounds to 90 but misses
    assert r["rate_percent"] == 90 and r["meets_target"] is False


def test_overdue(seed):
    over = sorted(t["id"] for t in team_todos(seed, "team_lead") if is_overdue(t["due_date"], t["done_at"], TODAY))
    assert over == ["t12", "t31"]


def test_rocks(seed):
    def ms(r):
        return [m for m in seed["milestones"] if m["rock_id"] == r]

    got = {r["id"]: (rock_status(r["status"], ms(r["id"]), TODAY), rock_progress(r["status"], ms(r["id"])))
           for r in seed["rocks"]}
    assert got["r1"] == ("on_track", 33)
    assert got["r2"] == ("off_track", 13)
    assert got["r3"] == ("complete", 100)
    assert got["r4"] == ("off_track", 0)
    assert got["r5"] == got["r6"] == got["r7"] == ("on_track", 0)


def test_issue_order(seed):
    lead = [i for i in seed["issues"] if i["team_id"] == "team_lead"]
    assert issue_order(lead) == ["i2", "i1", "i5", "i3", "i4"]


def test_issue_order_null_priority_last_and_id_tiebreak():
    t = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def mk(id, p):
        return {"id": id, "priority": p, "created_at": t, "solved_at": None}

    assert issue_order([mk("a", None), mk("c", 1), mk("b", 1)]) == ["b", "c", "a"]


def test_meeting_rating():
    assert meeting_rating([8, 9, 7]) == 8.0
    assert meeting_rating([8, 9, 8, 8]) == 8.3
    assert meeting_rating([]) is None


@pytest.mark.parametrize("mid,week,solved,created,rating", [
    ("mt1", date(2026, 10, 19), ["i7"], ["t20"], 8.0),
    ("mt2", date(2026, 10, 26), ["i6"], ["t30"], 8.3),
])
def test_meeting_summary(seed, mid, week, solved, created, rating):
    m = next(m for m in seed["meetings"] if m["id"] == mid)
    team = m["team_id"]
    s = meeting_summary(m, [x for x in seed["measurables"] if x["team_id"] == team], seed["score_map"],
                        [i for i in seed["issues"] if i["team_id"] == team], team_todos(seed, team))
    assert (s["scorecard_week"], s["issues_solved"], s["todos_created"], s["rating"]) == (week, solved, created, rating)
    assert s["attendee_ids"] == ["u1", "u2", "u3", "u4", "u5"]
    if mid == "mt1":
        assert s["measurable_status"]["m5"] == "off_track"
