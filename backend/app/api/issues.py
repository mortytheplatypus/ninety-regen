"""Issue writes (brief 2.5): create, set priority, solve."""
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.schemas import Created, IssueIn, IssuePriorityIn, SolveIn
from app.core.clock import clock
from app.db import get_conn
from app.deps import issue_writer, team_writer
from app.realtime import publish_changed

router = APIRouter(prefix="/api", tags=["issues"])


@router.post("/teams/{team_id}/issues", status_code=201, response_model=Created,
             summary="Create an Issue owned by the caller")
async def create_issue(team_id: str, body: IssueIn, user=Depends(team_writer), conn=Depends(get_conn)):
    issue_id = str(uuid4())
    await conn.execute(
        "INSERT INTO issues (id, team_id, title, owner_id, priority, created_at) VALUES ($1, $2, $3, $4, $5, $6)",
        issue_id, team_id, body.title, user["id"], body.priority, clock.now())
    await publish_changed(team_id, "issues")
    return {"id": issue_id}


@router.patch("/issues/{issue_id}", status_code=204, response_class=Response,
              summary="Set or clear an open Issue's priority")
async def set_priority(body: IssuePriorityIn, issue=Depends(issue_writer), conn=Depends(get_conn)):
    if not await conn.fetchval("UPDATE issues SET priority = $2 WHERE id = $1 AND solved_at IS NULL RETURNING id",
                               issue["id"], body.priority):
        raise HTTPException(409, "issue is already solved")
    await publish_changed(issue["team_id"], "issues")


@router.post("/issues/{issue_id}/solve", status_code=204, response_class=Response,
             summary="Solve an Issue with a resolution note")
async def solve(body: SolveIn, issue=Depends(issue_writer), conn=Depends(get_conn)):
    # the WHERE makes a concurrent second solve a 409 too, not a silent overwrite
    if not await conn.fetchval(
            "UPDATE issues SET solved_at = $2, resolution_note = $3 WHERE id = $1 AND solved_at IS NULL RETURNING id",
            issue["id"], clock.now(), body.note):
        raise HTTPException(409, "issue is already solved")
    await publish_changed(issue["team_id"], "issues", "scorecard")  # a solved Issue frees its Scorecard cell
