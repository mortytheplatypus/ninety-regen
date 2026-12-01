"""Team page reads (brief 2.5): thin HTTP over services/teams."""
from typing import Literal

from fastapi import APIRouter, Depends

from app.core.db import get_conn
from app.deps import get_current_user, team_reader
from app.schemas import Issue, Me, Member, Rock, Scorecard, TodoList
from app.services import teams as teams_service

router = APIRouter(prefix="/api", tags=["team"])


@router.get(
    "/users",
    response_model=list[Member],
    summary="Users in the caller's company (names for summaries)",
)
async def users(
    user=Depends(get_current_user),
    conn=Depends(get_conn),
):
    return await teams_service.list_users(conn, user)


@router.get(
    "/me",
    response_model=Me,
    summary="The current user and the teams they can open",
)
async def me(
    user=Depends(get_current_user),
    conn=Depends(get_conn),
):
    return await teams_service.me(conn, user)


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
    return await teams_service.members(conn, team_id)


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
    return await teams_service.scorecard(conn, team_id, user["company_id"])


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
    return await teams_service.issues(conn, team_id, user["company_id"], state)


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
    return await teams_service.todos(conn, team_id, user["company_id"])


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
    return await teams_service.rocks(conn, team_id, user["company_id"])
