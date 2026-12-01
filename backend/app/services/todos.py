"""To-Do business logic: rules, repository calls, then publish. Raises ServiceError, never HTTPException."""
from datetime import timedelta
from uuid import uuid4

from app.core.clock import clock
from app.errors import ErrorKind, ServiceError
from app.realtime import publish_changed
from app.repositories import todos as todos_repo
from app.routers.meetings import publish_meeting  # shortcut: moves to services/meetings with the meetings slice
from app.rules.constants import TODO_DUE_DAYS
from app.rules.time import company_today


async def create(conn, issue: dict, title: str, owner_id: str) -> str:
    if not await todos_repo.owner_is_eligible(conn, issue["team_id"], owner_id):
        raise ServiceError(ErrorKind.INVALID, "owner must be one of the team's Admins or Team Members")

    now = clock.now()

    todo_id = str(uuid4())

    await todos_repo.insert(
        conn,
        todo_id,
        issue["team_id"],
        title,
        owner_id,
        company_today(now) + timedelta(days=TODO_DUE_DAYS),
        issue["id"],
        now,
    )

    await publish_changed(issue["team_id"], "todos")

    await publish_meeting(conn, issue["team_id"])  # Conclude lists the meeting's new To-Dos

    return todo_id


async def mark_done(conn, todo: dict) -> None:
    # coalesce in the query: marking an already-done To-Do keeps its original done time
    await todos_repo.mark_done(conn, todo["id"], clock.now())

    await publish_changed(todo["team_id"], "todos")


async def undo_done(conn, todo: dict) -> None:
    await todos_repo.undo_done(conn, todo["id"])

    await publish_changed(todo["team_id"], "todos")
