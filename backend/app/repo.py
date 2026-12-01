"""Read a team's rows in the shapes app/rules consume (the same shapes as seed.json, parsed)."""
from collections import defaultdict

from app.queries import QUERY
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
        for r in await conn.fetch(QUERY.LOADER.MEASURABLES, team_id)
    ]

    score_map = {
        (r["measurable_id"], r["week_start"]): r["value"]
        for r in await conn.fetch(QUERY.LOADER.SCORES, team_id)
    }

    rocks = [dict(r) for r in await conn.fetch(QUERY.LOADER.ROCKS, team_id)]

    milestones = [dict(r) for r in await conn.fetch(QUERY.LOADER.MILESTONES, team_id)]

    issues = []

    for r in await conn.fetch(QUERY.LOADER.ISSUES, team_id):
        issue = {k: r[k] for k in ("id", "team_id", "title", "owner_id", "priority", "created_at",
                                   "solved_at", "resolution_note")}

        issue["source"] = _source(r)

        issue["source_rock"] = ({"rock_id": r["source_rock_id"], "rock_title": r["source_rock_title"]}
                                if r["source_rock_id"] else None)

        issue["source_todo"] = ({"todo_id": r["source_todo_id"], "todo_title": r["source_todo_title"]}
                                if r["source_todo_id"] else None)

        issues.append(issue)

    todos = [dict(r) for r in await conn.fetch(QUERY.LOADER.TODOS, team_id)]

    ratings = defaultdict(list)

    for r in await conn.fetch(QUERY.LOADER.RATINGS, team_id):
        ratings[r["meeting_id"]].append({"user_id": r["user_id"], "rating": r["rating"]})

    meetings = [
        {**dict(r), "attendee_ids": list(r["attendee_ids"]), "ratings": ratings[r["id"]]}
        for r in await conn.fetch(QUERY.LOADER.ENDED_MEETINGS, team_id)
    ]

    return {"measurables": measurables, "score_map": score_map, "rocks": rocks, "milestones": milestones,
            "issues": issues, "todos": todos, "meetings": meetings}
