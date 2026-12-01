"""Issue writes (brief 2.5): create, set priority, solve."""
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.schemas import Created, IssueIn, IssuePriorityIn, MakeIssueIn, SolveIn
from app.core.clock import clock
from app.db import get_conn
from app.deps import get_current_user, issue_writer, team_writer, todo_writer
from app.realtime import publish_changed
from app.repo import load_team
from app.rules.business import rock_status
from app.rules.constants import OFF_TRACK
from app.rules.time import company_today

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
    issue_id = str(uuid4())
    await conn.execute(
        "INSERT INTO issues (id, team_id, title, owner_id, priority, created_at) VALUES ($1, $2, $3, $4, $5, $6)",
        issue_id, team_id, body.title, user["id"], body.priority, clock.now())
    await publish_changed(team_id, "issues")
    return {"id": issue_id}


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
    data = await load_team(conn, team_id)
    rock = next((r for r in data["rocks"] if r["id"] == rock_id), None)
    if rock is None:
        raise HTTPException(404, "rock not found")
    milestones = [m for m in data["milestones"] if m["rock_id"] == rock_id]
    # Recomputed here, never trusted from the client.
    if rock_status(rock["status"], milestones, company_today(clock.now())) != OFF_TRACK:
        raise HTTPException(409, "only an off-track Rock can be made an Issue")
    issue_id = str(uuid4())
    await conn.execute(
        "INSERT INTO issues (id, team_id, title, owner_id, created_at, source_rock_id) VALUES ($1, $2, $3, $4, $5, $6)",
        issue_id, team_id, (body and body.title) or f"{rock['title']} – off track", user["id"], clock.now(), rock_id)
    await publish_changed(team_id, "issues")
    return {"id": issue_id}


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
    row = await conn.fetchrow("SELECT title, done_at FROM todos WHERE id = $1", todo["id"])
    if row["done_at"] is not None:
        raise HTTPException(409, "only a To-Do that isn't done can be made an Issue")
    issue_id = str(uuid4())
    await conn.execute(
        "INSERT INTO issues (id, team_id, title, owner_id, created_at, source_todo_id) VALUES ($1, $2, $3, $4, $5, $6)",
        issue_id, todo["team_id"], (body and body.title) or f"To-Do not done: {row['title']}", user["id"], clock.now(),
        todo["id"])
    await publish_changed(todo["team_id"], "issues")
    return {"id": issue_id}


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
    if not await conn.fetchval("UPDATE issues SET priority = $2 WHERE id = $1 AND solved_at IS NULL RETURNING id",
                               issue["id"], body.priority):
        raise HTTPException(409, "issue is already solved")
    await publish_changed(issue["team_id"], "issues")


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
    # the WHERE makes a concurrent second solve a 409 too, not a silent overwrite
    if not await conn.fetchval(
            "UPDATE issues SET solved_at = $2, resolution_note = $3 WHERE id = $1 AND solved_at IS NULL RETURNING id",
            issue["id"], clock.now(), body.note):
        raise HTTPException(409, "issue is already solved")
    await publish_changed(issue["team_id"], "issues", "scorecard")  # a solved Issue frees its Scorecard cell
