"""Team page reads (brief 2.5). Every value is computed by app/rules from load_team's rows."""
from typing import Literal

from fastapi import APIRouter, Depends

from app.api.schemas import Issue, Me, Member, Rock, Scorecard, TodoList
from app.core.clock import clock
from app.db import get_conn
from app.deps import get_current_user, team_reader
from app.repo import load_team
from app.rules.business import (
    is_overdue, issue_order, measurable_status, rock_progress, rock_status, todo_completion,
)
from app.rules.constants import ADMIN
from app.rules.time import company_today, last_13_weeks, last_closed_week, quarter_of

router = APIRouter(prefix="/api", tags=["team"])

# shortcut: each read loads the whole team via load_team (a few small queries); add per-section queries if teams grow.


async def _user_names(
    conn,
    company_id: str,
) -> dict[str, str]:
    return {r["id"]: r["name"] for r in await conn.fetch("SELECT id, name FROM users WHERE company_id = $1", company_id)}


@router.get(
    "/users",
    response_model=list[Member],
    summary="Users in the caller's company (names for summaries)",
)
async def users(
    user=Depends(get_current_user),
    conn=Depends(get_conn),
):
    return [dict(r) for r in await conn.fetch(
        "SELECT id, name, role FROM users WHERE company_id = $1 ORDER BY id", user["company_id"])]


@router.get(
    "/me",
    response_model=Me,
    summary="The current user and the teams they can open",
)
async def me(
    user=Depends(get_current_user),
    conn=Depends(get_conn),
):
    if user["role"] == ADMIN:
        teams = await conn.fetch("SELECT id, name FROM teams WHERE company_id = $1 ORDER BY name", user["company_id"])
    else:
        teams = await conn.fetch(
            "SELECT t.id, t.name FROM teams t JOIN team_memberships m ON m.team_id = t.id "
            "WHERE m.user_id = $1 ORDER BY t.name", user["id"])
    return {**user, "teams": [dict(t) for t in teams]}


@router.get(
    "/teams/{team_id}/members",
    response_model=list[Member],
    summary="Team members (for owner pickers)",
)
async def members(
    team_id: str,
    user=Depends(team_reader),
    conn=Depends(get_conn),
):
    rows = await conn.fetch(
        "SELECT u.id, u.name, u.role FROM users u JOIN team_memberships m ON m.user_id = u.id "
        "WHERE m.team_id = $1 ORDER BY u.name", team_id)
    return [dict(r) for r in rows]


@router.get(
    "/teams/{team_id}/scorecard",
    response_model=Scorecard,
    summary="Measurables by week for the last 13 weeks, with status",
)
async def scorecard(
    team_id: str,
    user=Depends(team_reader),
    conn=Depends(get_conn),
):
    now = clock.now()
    data = await load_team(conn, team_id)
    names = await _user_names(conn, user["company_id"])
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


@router.get(
    "/teams/{team_id}/issues",
    response_model=list[Issue],
    summary="Unsolved Issues in Issue order, or solved Issues newest first",
)
async def issues(
    team_id: str,
    state: Literal["open", "solved"] = "open",
    user=Depends(team_reader),
    conn=Depends(get_conn),
):
    data = await load_team(conn, team_id)
    names = await _user_names(conn, user["company_id"])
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


@router.get(
    "/teams/{team_id}/todos",
    response_model=TodoList,
    summary="To-Dos (open first), overdue flags, and last closed week's completion rate",
)
async def todos(
    team_id: str,
    user=Depends(team_reader),
    conn=Depends(get_conn),
):
    now = clock.now()
    today = company_today(now)
    closed_week = last_closed_week(now)
    data = await load_team(conn, team_id)
    names = await _user_names(conn, user["company_id"])
    issue_titles = {i["id"]: i["title"] for i in data["issues"]}

    ordered = sorted(data["todos"], key=lambda t: (t["done_at"] is not None, t["due_date"], t["id"]))
    return {
        "todos": [{**t, "owner_name": names[t["owner_id"]],
                   "overdue": is_overdue(t["due_date"], t["done_at"], today),
                   "source_issue_title": issue_titles.get(t["source_issue_id"])} for t in ordered],
        "completion_week": closed_week,
        "completion": todo_completion(data["todos"], closed_week),
    }


@router.get(
    "/teams/{team_id}/rocks",
    response_model=list[Rock],
    summary="Current quarter's Rocks with computed status, progress and Milestones",
)
async def rocks(
    team_id: str,
    user=Depends(team_reader),
    conn=Depends(get_conn),
):
    today = company_today(clock.now())
    data = await load_team(conn, team_id)
    names = await _user_names(conn, user["company_id"])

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
