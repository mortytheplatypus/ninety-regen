"""Scorecard data access: SQL only, no rules and no HTTP."""
from datetime import date, datetime

from app.queries import QUERY


async def measurable_on_team(conn, measurable_id: str, team_id: str) -> bool:
    return bool(await conn.fetchval(QUERY.SCORECARD.MEASURABLE_ON_TEAM, measurable_id, team_id))


async def upsert_score(conn, measurable_id: str, week: date, value) -> None:
    await conn.execute(QUERY.SCORECARD.SCORE_UPSERT, measurable_id, week, value)


async def delete_score(conn, measurable_id: str, week: date) -> None:
    await conn.execute(QUERY.SCORECARD.SCORE_DELETE, measurable_id, week)


async def get_measurable_goal(conn, measurable_id: str):
    return await conn.fetchrow(QUERY.SCORECARD.MEASURABLE_GOAL, measurable_id)


async def get_score_value(conn, measurable_id: str, week: date):
    return await conn.fetchval(QUERY.SCORECARD.SCORE_VALUE, measurable_id, week)


async def insert_issue_from_cell(
    conn,
    issue_id: str,
    team_id: str,
    title: str,
    owner_id: str,
    created_at: datetime,
    measurable_id: str,
    week: date,
) -> str | None:
    """The new Issue's id, or None if the cell already has an unsolved Issue."""

    return await conn.fetchval(
        QUERY.SCORECARD.ISSUE_INSERT_FROM_CELL,
        issue_id,
        team_id,
        title,
        owner_id,
        created_at,
        measurable_id,
        week,
    )


async def open_issue_for_cell(conn, measurable_id: str, week: date) -> str | None:
    return await conn.fetchval(QUERY.SCORECARD.ISSUE_OPEN_FOR_CELL, measurable_id, week)
