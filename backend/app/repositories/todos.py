"""To-Do data access: SQL only, no rules and no HTTP."""
from datetime import date, datetime

from app.queries import QUERY
from app.rules.constants import OBSERVER


async def owner_is_eligible(conn, team_id: str, owner_id: str) -> bool:
    return bool(await conn.fetchval(QUERY.TODOS.OWNER_ELIGIBLE, team_id, owner_id, OBSERVER))


async def insert(
    conn,
    todo_id: str,
    team_id: str,
    title: str,
    owner_id: str,
    due_date: date,
    source_issue_id: str,
    created_at: datetime,
) -> None:
    await conn.execute(QUERY.TODOS.INSERT, todo_id, team_id, title, owner_id, due_date, source_issue_id, created_at)


async def mark_done(conn, todo_id: str, at: datetime) -> None:
    await conn.execute(QUERY.TODOS.MARK_DONE, todo_id, at)


async def undo_done(conn, todo_id: str) -> None:
    await conn.execute(QUERY.TODOS.UNDO_DONE, todo_id)


async def get_for_write(conn, todo_id: str):
    return await conn.fetchrow(QUERY.DEPS.TODO_FOR_WRITE, todo_id)
