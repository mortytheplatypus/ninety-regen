"""Issue writes (brief 2.5): create, set priority, solve."""
from fastapi import APIRouter, Depends, Response

from app.db import get_conn
from app.deps import get_current_user, issue_writer, team_writer, todo_writer
from app.routers.schemas import Created, IssueIn, IssuePriorityIn, MakeIssueIn, SolveIn
from app.services import issues as issues_service

router = APIRouter(prefix="/api", tags=["issues"])


@router.post(
    "/teams/{team_id}/issues",
    status_code=201,
    response_model=Created,
    summary="Create an Issue owned by the caller",
)
async def create_issue(
    team_id: str,
    body: IssueIn,
    user=Depends(team_writer),
    conn=Depends(get_conn),
):
    return {"id": await issues_service.create(conn, team_id, user["id"], body.title, body.priority)}


@router.post(
    "/teams/{team_id}/rocks/{rock_id}/issues",
    status_code=201,
    response_model=Created,
    summary="Make an Issue from an off-track Rock; a Rock can have as many as it takes",
)
async def make_rock_issue(
    team_id: str,
    rock_id: str,
    body: MakeIssueIn | None = None,
    user=Depends(team_writer),
    conn=Depends(get_conn),
):
    return {"id": await issues_service.make_from_rock(conn, team_id, rock_id, user["id"], body and body.title)}


@router.post(
    "/todos/{todo_id}/issues",
    status_code=201,
    response_model=Created,
    summary="Make an Issue from a To-Do that isn't done; a To-Do can have as many as it takes",
)
async def make_todo_issue(
    body: MakeIssueIn | None = None,
    todo=Depends(todo_writer),
    user=Depends(get_current_user),
    conn=Depends(get_conn),
):
    return {"id": await issues_service.make_from_todo(conn, todo, user["id"], body and body.title)}


@router.patch(
    "/issues/{issue_id}",
    status_code=204,
    response_class=Response,
    summary="Set or clear an open Issue's priority",
)
async def set_priority(
    body: IssuePriorityIn,
    issue=Depends(issue_writer),
    conn=Depends(get_conn),
):
    await issues_service.set_priority(conn, issue, body.priority)


@router.post(
    "/issues/{issue_id}/solve",
    status_code=204,
    response_class=Response,
    summary="Solve an Issue with a resolution note",
)
async def solve(
    body: SolveIn,
    issue=Depends(issue_writer),
    conn=Depends(get_conn),
):
    await issues_service.solve(conn, issue, body.note)
