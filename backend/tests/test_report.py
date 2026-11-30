"""Rules report against the seeded db (rolled back), at the seed's "now" and across a week boundary."""
import json
from datetime import datetime, timezone

from app.report import build_report

NOW = datetime(2026, 11, 11, 15, 0, tzinfo=timezone.utc)


async def test_report_shape_and_known_values(conn):
    report = json.loads(json.dumps(await build_report(conn, NOW)))  # must be JSON-serialisable
    assert report["now"] == "2026-11-11T15:00:00Z"
    assert set(report["teams"]) == {"team_lead", "team_sales", "team_ops"}

    lead = report["teams"]["team_lead"]
    weeks = list(lead["measurable_status"]["m1"])
    assert len(weeks) == 13 and weeks[0] == "2026-08-17" and weeks[-1] == "2026-11-09"
    assert list(lead["todo_completion"]) == weeks
    assert lead["todo_completion"]["2026-08-17"] is None
    assert lead["todo_completion"]["2026-11-02"] == {"due": 10, "done": 9, "rate_percent": 90, "meets_target": True}
    assert lead["measurable_status"]["m1"]["2026-11-09"] == "pending"
    assert lead["overdue_todos"] == ["t12", "t31"]
    assert lead["rocks"]["r2"] == {"status": "off_track", "progress_percent": 13}
    assert lead["issue_order"] == ["i2", "i1", "i5", "i3", "i4"]
    assert lead["meetings"]["mt2"] == {
        "scorecard_week": "2026-10-26",
        "measurable_status": {"m1": "off_track", "m2": "on_track", "m3": "on_track", "m4": "off_track",
                              "m5": "on_track"},
        "issues_solved": ["i6"], "todos_created": ["t30"],
        "attendee_ids": ["u1", "u2", "u3", "u4", "u5"], "rating": 8.3,
    }


async def test_week_rolls_over_at_chicago_midnight(conn):
    # Sunday 23:59:59 Chicago (CST, UTC-6) vs Monday 00:00:00
    before = await build_report(conn, datetime(2026, 11, 16, 5, 59, 59, tzinfo=timezone.utc))
    after = await build_report(conn, datetime(2026, 11, 16, 6, 0, 0, tzinfo=timezone.utc))
    m1_before = before["teams"]["team_lead"]["measurable_status"]["m1"]
    m1_after = after["teams"]["team_lead"]["measurable_status"]["m1"]
    assert max(m1_before) == "2026-11-09" and m1_before["2026-11-09"] == "pending"
    assert max(m1_after) == "2026-11-16" and m1_after["2026-11-09"] == "off_track"
