"""Team page reads (brief 2.5). Every value is computed by app/rules from load_team's rows."""
from typing import Literal

from app.core.clock import clock
from app.repositories import teams as teams_repo
from app.repositories import users as users_repo
from app.repositories.teams import load_team
from app.rules.business import (
    is_overdue, issue_order, measurable_status, rock_progress, rock_status, todo_completion,
)
from app.rules.constants import ADMIN
from app.rules.time import company_today, last_13_weeks, last_closed_week, quarter_of

# shortcut: each read loads the whole team via load_team (a few small queries); add per-section queries if teams grow.


async def list_users(conn, user: dict) -> list[dict]:
    return await users_repo.list_by_company(conn, user["company_id"])


async def me(conn, user: dict) -> dict:
    if user["role"] == ADMIN:
        teams = await teams_repo.list_by_company(conn, user["company_id"])
    else:
        teams = await teams_repo.list_by_member(conn, user["id"])

    return {**user, "teams": teams}


async def members(conn, team_id: str) -> list[dict]:
    return await teams_repo.list_members(conn, team_id)


async def scorecard(conn, team_id: str, company_id: str) -> dict:
    now = clock.now()

    data = await load_team(conn, team_id)

    names = await users_repo.names_by_company(conn, company_id)

    weeks = last_13_weeks(now)

    open_issue_by_cell = {
        (i["source"]["measurable_id"], i["source"]["week_start"]): i["id"]
        for i in data["issues"] if i["source"] and i["solved_at"] is None
    }

    rows = []

    for m in data["measurables"]:
        cells = []

        for week in weeks:
            value = data["score_map"].get((m["id"], week))

            cells.append({"week": week, "value": value,
                          "status": measurable_status(m["goal"], value, week, now),
                          "open_issue_id": open_issue_by_cell.get((m["id"], week))})

        rows.append({**m, "owner_name": names[m["owner_id"]], "cells": cells})

    return {"weeks": weeks, "current_week": weeks[-1], "last_closed_week": weeks[-2], "measurables": rows}


async def issues(conn, team_id: str, company_id: str, state: Literal["open", "solved"]) -> list[dict]:
    data = await load_team(conn, team_id)

    names = await users_repo.names_by_company(conn, company_id)

    measurable_names = {m["id"]: m["name"] for m in data["measurables"]}

    if state == "open":
        by_id = {i["id"]: i for i in data["issues"]}

        ordered = [by_id[issue_id] for issue_id in issue_order(data["issues"])]
    else:
        ordered = sorted((i for i in data["issues"] if i["solved_at"]), key=lambda i: i["solved_at"], reverse=True)

    def shape(issue):
        source = issue["source"]

        if source:
            source = {**source, "measurable_name": measurable_names[source["measurable_id"]]}

        return {**issue, "owner_name": names[issue["owner_id"]], "source": source}

    return [shape(i) for i in ordered]


async def todos(conn, team_id: str, company_id: str) -> dict:
    now = clock.now()

    today = company_today(now)

    closed_week = last_closed_week(now)

    data = await load_team(conn, team_id)

    names = await users_repo.names_by_company(conn, company_id)

    issue_titles = {i["id"]: i["title"] for i in data["issues"]}

    ordered = sorted(data["todos"], key=lambda t: (t["done_at"] is not None, t["due_date"], t["id"]))

    return {
        "todos": [{**t, "owner_name": names[t["owner_id"]],
                   "overdue": is_overdue(t["due_date"], t["done_at"], today),
                   "source_issue_title": issue_titles.get(t["source_issue_id"])} for t in ordered],
        "completion_week": closed_week,
        "completion": todo_completion(data["todos"], closed_week),
    }


async def rocks(conn, team_id: str, company_id: str) -> list[dict]:
    today = company_today(clock.now())

    data = await load_team(conn, team_id)

    names = await users_repo.names_by_company(conn, company_id)

    result = []

    for rock in data["rocks"]:
        if rock["quarter"] != quarter_of(today):
            continue

        milestones = sorted((m for m in data["milestones"] if m["rock_id"] == rock["id"]),
                            key=lambda m: (m["due_date"], m["id"]))

        result.append({
            **rock, "owner_name": names[rock["owner_id"]],
            "status": rock_status(rock["status"], milestones, today),
            "progress_percent": rock_progress(rock["status"], milestones),
            "milestones": [{**m, "past_due": not m["done"] and m["due_date"] < today} for m in milestones],
        })

    return result
