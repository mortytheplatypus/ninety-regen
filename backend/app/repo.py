"""Read a team's rows in the shapes app/rules consume (the same shapes as seed.json, parsed)."""
from collections import defaultdict

from app.rules.constants import BETWEEN


def goal_from_row(row) -> dict:
    if row["goal_type"] == BETWEEN:
        return {"type": BETWEEN, "min": row["goal_min"], "max": row["goal_max"]}
    return {"type": row["goal_type"], "value": row["goal_value"]}


def _source(row) -> dict | None:
    if row["source_measurable_id"] is None:
        return None
    return {"measurable_id": row["source_measurable_id"], "week_start": row["source_week_start"]}


async def load_team(conn, team_id: str) -> dict:
    """Everything the rules need for one team. `meetings` holds ended meetings only."""
    measurables = [
        {"id": r["id"], "team_id": r["team_id"], "name": r["name"], "owner_id": r["owner_id"],
         "unit": r["unit"], "goal": goal_from_row(r)}
        for r in await conn.fetch("SELECT * FROM measurables WHERE team_id = $1 ORDER BY id", team_id)
    ]

    score_map = {
        (r["measurable_id"], r["week_start"]): r["value"]
        for r in await conn.fetch(
            "SELECT s.measurable_id, s.week_start, s.value FROM measurable_scores s "
            "JOIN measurables m ON m.id = s.measurable_id WHERE m.team_id = $1", team_id)
    }

    rocks = [dict(r) for r in await conn.fetch(
        "SELECT id, team_id, title, owner_id, quarter, status FROM rocks WHERE team_id = $1 ORDER BY id", team_id)]

    milestones = [dict(r) for r in await conn.fetch(
        "SELECT ms.id, ms.rock_id, ms.title, ms.due_date, ms.done FROM milestones ms "
        "JOIN rocks r ON r.id = ms.rock_id WHERE r.team_id = $1 ORDER BY ms.id", team_id)]

    issues = []
    for r in await conn.fetch(
            "SELECT i.*, k.title AS source_rock_title, t.title AS source_todo_title FROM issues i "
            "LEFT JOIN rocks k ON k.id = i.source_rock_id LEFT JOIN todos t ON t.id = i.source_todo_id "
            "WHERE i.team_id = $1 ORDER BY i.id", team_id):
        issue = {k: r[k] for k in ("id", "team_id", "title", "owner_id", "priority", "created_at",
                                   "solved_at", "resolution_note")}
        issue["source"] = _source(r)
        issue["source_rock"] = ({"rock_id": r["source_rock_id"], "rock_title": r["source_rock_title"]}
                                if r["source_rock_id"] else None)
        issue["source_todo"] = ({"todo_id": r["source_todo_id"], "todo_title": r["source_todo_title"]}
                                if r["source_todo_id"] else None)
        issues.append(issue)

    todos = [dict(r) for r in await conn.fetch(
        "SELECT id, team_id, title, owner_id, due_date, done_at, source_issue_id, created_at "
        "FROM todos WHERE team_id = $1 ORDER BY id", team_id)]

    ratings = defaultdict(list)
    for r in await conn.fetch(
            "SELECT mr.meeting_id, mr.user_id, mr.rating FROM meeting_ratings mr "
            "JOIN meetings m ON m.id = mr.meeting_id WHERE m.team_id = $1 ORDER BY mr.user_id", team_id):
        ratings[r["meeting_id"]].append({"user_id": r["user_id"], "rating": r["rating"]})

    meetings = [
        {**dict(r), "attendee_ids": list(r["attendee_ids"]), "ratings": ratings[r["id"]]}
        for r in await conn.fetch(
            "SELECT m.id, m.team_id, m.facilitator_id, m.started_at, m.ended_at, "
            "  coalesce((SELECT array_agg(a.user_id ORDER BY a.user_id) FROM meeting_attendees a "
            "            WHERE a.meeting_id = m.id), '{}') AS attendee_ids "
            "FROM meetings m WHERE m.team_id = $1 AND m.ended_at IS NOT NULL ORDER BY m.id", team_id)
    ]

    return {"measurables": measurables, "score_map": score_map, "rocks": rocks, "milestones": milestones,
            "issues": issues, "todos": todos, "meetings": meetings}
