"""Team data access: SQL only. `load_team` reads a team's rows in the shapes app/rules consume (same as seed.json)."""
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


async def list_ids(conn) -> list[str]:
    return [r["id"] for r in await conn.fetch(QUERY.REPORT.ALL_TEAM_IDS)]


async def list_by_company(conn, company_id: str) -> list[dict]:
    return [dict(r) for r in await conn.fetch(QUERY.TEAMS.TEAMS_BY_COMPANY, company_id)]


async def list_by_member(conn, user_id: str) -> list[dict]:
    return [dict(r) for r in await conn.fetch(QUERY.TEAMS.TEAMS_BY_MEMBER, user_id)]


async def list_members(conn, team_id: str) -> list[dict]:
    return [dict(r) for r in await conn.fetch(QUERY.TEAMS.TEAM_MEMBERS, team_id)]


async def get_access(conn, team_id: str, user_id: str):
    """company_id and is_member for the access check; None if the team doesn't exist."""

    return await conn.fetchrow(QUERY.DEPS.TEAM_ACCESS, team_id, user_id)
