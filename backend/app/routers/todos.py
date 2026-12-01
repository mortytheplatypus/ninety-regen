"""To-Do writes (brief 2.5): add one to an Issue, mark done, undo."""
from fastapi import APIRouter, Depends, Response

from app.db import get_conn
from app.deps import issue_writer, todo_writer
from app.routers.schemas import Created, TodoIn
from app.services import todos as todos_service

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
    return {"id": await todos_service.create(conn, issue, body.title, body.owner_id)}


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
    await todos_service.mark_done(conn, todo)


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
    await todos_service.undo_done(conn, todo)
