"""Issue data access: SQL only, no rules and no HTTP."""
from datetime import datetime

from app.queries import QUERY


async def insert(
    conn,
    issue_id: str,
    team_id: str,
    title: str,
    owner_id: str,
    priority: int | None,
    created_at: datetime,
) -> None:
    await conn.execute(QUERY.ISSUES.INSERT, issue_id, team_id, title, owner_id, priority, created_at)


async def insert_from_rock(
    conn,
    issue_id: str,
    team_id: str,
    title: str,
    owner_id: str,
    created_at: datetime,
    rock_id: str,
) -> None:
    await conn.execute(QUERY.ISSUES.INSERT_FROM_ROCK, issue_id, team_id, title, owner_id, created_at, rock_id)


async def insert_from_todo(
    conn,
    issue_id: str,
    team_id: str,
    title: str,
    owner_id: str,
    created_at: datetime,
    todo_id: str,
) -> None:
    await conn.execute(QUERY.ISSUES.INSERT_FROM_TODO, issue_id, team_id, title, owner_id, created_at, todo_id)


async def get_todo_title_and_done(conn, todo_id: str):
    return await conn.fetchrow(QUERY.ISSUES.TODO_TITLE_AND_DONE, todo_id)


async def set_priority(conn, issue_id: str, priority: int | None) -> bool:
    """False if the Issue is already solved."""

    return bool(await conn.fetchval(QUERY.ISSUES.SET_PRIORITY, issue_id, priority))


async def solve(conn, issue_id: str, at: datetime, note: str) -> bool:
    """False if the Issue is already solved."""

    return bool(await conn.fetchval(QUERY.ISSUES.SOLVE, issue_id, at, note))


async def get_for_write(conn, issue_id: str):
    return await conn.fetchrow(QUERY.DEPS.ISSUE_FOR_WRITE, issue_id)
