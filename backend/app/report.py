"""Rules report: every computed value in brief 2.6, for every team, at clock.now().

Usage (from backend/):  python -m app.report > ../rules_report.json
"""
import asyncio
import json
from datetime import datetime, timezone

import asyncpg

from app.queries import QUERY
from app.core.clock import clock
from app.db import PG_DSN
from app.repo import load_team
from app.rules.business import (
    is_overdue, issue_order, measurable_status, meeting_summary, rock_progress, rock_status, todo_completion,
)
from app.rules.time import company_today, last_13_weeks


def summary_json(meeting: dict, data: dict) -> dict:
    """An ended meeting's summary, JSON-ready: what the report prints and what meetings.summary stores."""

    summary = meeting_summary(meeting, data["measurables"], data["score_map"], data["issues"], data["todos"])

    return {**summary, "scorecard_week": summary["scorecard_week"].isoformat()}


def team_report(data: dict, now: datetime) -> dict:
    """`data` is load_team's output. Pure: no DB, no clock."""

    weeks = last_13_weeks(now)

    today = company_today(now)

    score_map = data["score_map"]

    measurable_statuses = {
        m["id"]: {week.isoformat(): measurable_status(m["goal"], score_map.get((m["id"], week)), week, now)
                  for week in weeks}
        for m in data["measurables"]
    }

    rocks = {}

    for rock in data["rocks"]:
        milestones = [ms for ms in data["milestones"] if ms["rock_id"] == rock["id"]]

        rocks[rock["id"]] = {"status": rock_status(rock["status"], milestones, today),
                             "progress_percent": rock_progress(rock["status"], milestones)}

    meetings = {meeting["id"]: summary_json(meeting, data) for meeting in data["meetings"]}

    return {
        "measurable_status": measurable_statuses,
        "todo_completion": {week.isoformat(): todo_completion(data["todos"], week) for week in weeks},
        "overdue_todos": sorted(t["id"] for t in data["todos"] if is_overdue(t["due_date"], t["done_at"], today)),
        "rocks": rocks,
        "issue_order": issue_order(data["issues"]),
        "meetings": meetings,
    }


async def build_report(conn, now: datetime) -> dict:
    team_ids = [r["id"] for r in await conn.fetch(QUERY.REPORT.ALL_TEAM_IDS)]

    return {
        "now": now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "teams": {team_id: team_report(await load_team(conn, team_id), now) for team_id in team_ids},
    }


async def main():
    conn = await asyncpg.connect(PG_DSN)

    try:
        report = await build_report(conn, clock.now())
    finally:
        await conn.close()

    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    asyncio.run(main())
