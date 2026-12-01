"""Scorecard writes (brief 2.5): set or clear one week's score (last save wins); Make it an Issue (duplicate-free)."""
from datetime import date

from fastapi import APIRouter, Depends, Response

from app.core.db import get_conn
from app.deps import team_writer
from app.schemas import Created, MakeIssueIn, ScoreIn
from app.services import scorecard as scorecard_service

router = APIRouter(prefix="/api", tags=["scorecard"])

SCORE_PATH = "/teams/{team_id}/measurables/{measurable_id}/scores/{week}"


@router.put(
    SCORE_PATH,
    status_code=204,
    response_class=Response,
    summary="Set a week's score (upsert)",
)
async def put_score(
    team_id: str,
    measurable_id: str,
    week: date,
    body: ScoreIn,
    user=Depends(team_writer),
    conn=Depends(get_conn),
):
    await scorecard_service.put_score(conn, team_id, measurable_id, week, body.value)


@router.delete(
    SCORE_PATH,
    status_code=204,
    response_class=Response,
    summary="Clear a week's score",
)
async def delete_score(
    team_id: str,
    measurable_id: str,
    week: date,
    user=Depends(team_writer),
    conn=Depends(get_conn),
):
    await scorecard_service.delete_score(conn, team_id, measurable_id, week)


@router.post(
    "/teams/{team_id}/measurables/{measurable_id}/weeks/{week}/issue",
    response_model=Created,
    status_code=201,
    responses={200: {"model": Created, "description": "The existing unsolved Issue"}},
    summary="Make it an Issue: create an Issue for an off-track cell, or return its unsolved one",
)
async def make_issue(
    team_id: str,
    measurable_id: str,
    week: date,
    response: Response,
    body: MakeIssueIn | None = None,
    user=Depends(team_writer),
    conn=Depends(get_conn),
):
    issue_id, created = await scorecard_service.make_issue(
        conn,
        team_id,
        measurable_id,
        week,
        user["id"],
        body and body.title,
    )

    if not created:
        response.status_code = 200

    return {"id": issue_id}
