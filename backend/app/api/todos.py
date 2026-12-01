"""To-Do writes (brief 2.5): add one to an Issue, mark done, undo."""
from datetime import timedelta
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.schemas import Created, TodoIn
from app.core.clock import clock
from app.db import get_conn
from app.api.meetings import publish_meeting
from app.deps import issue_writer, todo_writer
from app.realtime import publish_changed
from app.rules.constants import OBSERVER, TODO_DUE_DAYS
from app.rules.time import company_today

router = APIRouter(prefix="/api", tags=["todos"])


@router.post(
    "/issues/{issue_id}/todos",
    status_code=201,
    response_model=Created,
    summary="Add a To-Do linked to an Issue, due in 7 days (company calendar)",
)
async def create_todo(
    body: TodoIn,
    issue=Depends(issue_writer),
    conn=Depends(get_conn),
):
    owner_ok = await conn.fetchval(
        "SELECT 1 FROM users u JOIN team_memberships m ON m.user_id = u.id "
        "WHERE m.team_id = $1 AND u.id = $2 AND u.role <> $3", issue["team_id"], body.owner_id, OBSERVER)
    if not owner_ok:
        raise HTTPException(422, "owner must be one of the team's Admins or Team Members")
    now = clock.now()
    todo_id = str(uuid4())
    await conn.execute(
        "INSERT INTO todos (id, team_id, title, owner_id, due_date, source_issue_id, created_at) "
        "VALUES ($1, $2, $3, $4, $5, $6, $7)",
        todo_id, issue["team_id"], body.title, body.owner_id, company_today(now) + timedelta(days=TODO_DUE_DAYS),
        issue["id"], now)
    await publish_changed(issue["team_id"], "todos")
    await publish_meeting(conn, issue["team_id"])  # Conclude lists the meeting's new To-Dos
    return {"id": todo_id}


@router.post(
    "/todos/{todo_id}/done",
    status_code=204,
    response_class=Response,
    summary="Mark a To-Do done",
)
async def mark_done(
    todo=Depends(todo_writer),
    conn=Depends(get_conn),
):
    # coalesce: marking an already-done To-Do keeps its original done time
    await conn.execute("UPDATE todos SET done_at = coalesce(done_at, $2) WHERE id = $1", todo["id"], clock.now())
    await publish_changed(todo["team_id"], "todos")


@router.delete(
    "/todos/{todo_id}/done",
    status_code=204,
    response_class=Response,
    summary="Undo: mark a To-Do not done",
)
async def undo_done(
    todo=Depends(todo_writer),
    conn=Depends(get_conn),
):
    await conn.execute("UPDATE todos SET done_at = NULL WHERE id = $1", todo["id"])
    await publish_changed(todo["team_id"], "todos")
