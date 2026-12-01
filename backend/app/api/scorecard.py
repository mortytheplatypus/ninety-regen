"""Scorecard writes (brief 2.5): set or clear one week's score (last save wins); Make it an Issue (duplicate-free)."""
from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.schemas import Created, MakeIssueIn, ScoreIn
from app.core.clock import clock
from app.db import get_conn
from app.deps import team_writer
from app.realtime import publish_changed
from app.repo import goal_from_row
from app.rules.business import measurable_status
from app.rules.constants import OFF_TRACK
from app.rules.time import last_13_weeks

router = APIRouter(prefix="/api", tags=["scorecard"])

SCORE_PATH = "/teams/{team_id}/measurables/{measurable_id}/scores/{week}"


async def _check_cell(
    conn,
    team_id: str,
    measurable_id: str,
    week: date,
) -> None:
    """404 if the Measurable isn't this team's; 422 unless week is one of the 13 Mondays on the Scorecard."""
    if not await conn.fetchval("SELECT 1 FROM measurables WHERE id = $1 AND team_id = $2", measurable_id, team_id):
        raise HTTPException(404, "measurable not found on this team")
    if week not in last_13_weeks(clock.now()):
        raise HTTPException(422, "week must be a Monday within the Scorecard's 13 weeks")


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
    await _check_cell(conn, team_id, measurable_id, week)
    await conn.execute(
        "INSERT INTO measurable_scores VALUES ($1, $2, $3) "
        "ON CONFLICT (measurable_id, week_start) DO UPDATE SET value = EXCLUDED.value",
        measurable_id, week, body.value)
    await publish_changed(team_id, "scorecard")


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
    await _check_cell(conn, team_id, measurable_id, week)
    # value is NOT NULL, so clearing a score means deleting its row
    await conn.execute("DELETE FROM measurable_scores WHERE measurable_id = $1 AND week_start = $2", measurable_id, week)
    await publish_changed(team_id, "scorecard")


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
    await _check_cell(conn, team_id, measurable_id, week)
    m = await conn.fetchrow("SELECT name, goal_type, goal_value, goal_min, goal_max FROM measurables WHERE id = $1",
                            measurable_id)
    value = await conn.fetchval("SELECT value FROM measurable_scores WHERE measurable_id = $1 AND week_start = $2",
                                measurable_id, week)
    # Recomputed here, never trusted from the client.
    if measurable_status(goal_from_row(m), value, week, clock.now()) != OFF_TRACK:
        raise HTTPException(409, "only an off-track cell can be made an Issue")

    # The caller may name the Issue; otherwise the default. (An already-open Issue for the cell is returned as is.)
    title = (body and body.title) or f"{m['name']} – week of {week.strftime('%b')} {week.day}, {week.year}"
    # Duplicate-free under concurrency: the partial unique index uq_open_measurable_issue allows one unsolved
    # Issue per cell. A racing insert waits for the winner's commit, then DO NOTHING; each statement here runs
    # in its own READ COMMITTED snapshot, so the follow-up SELECT sees the winner's row. Loop in case that
    # Issue gets solved in between (then the next insert succeeds).
    for _ in range(3):
        new_id = await conn.fetchval(
            "INSERT INTO issues (id, team_id, title, owner_id, created_at, source_measurable_id, source_week_start) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7) "
            "ON CONFLICT (source_measurable_id, source_week_start) "
            "WHERE solved_at IS NULL AND source_measurable_id IS NOT NULL DO NOTHING RETURNING id",
            str(uuid4()), team_id, title, user["id"], clock.now(), measurable_id, week)
        if new_id:
            await publish_changed(team_id, "scorecard", "issues")
            return {"id": new_id}
        existing = await conn.fetchval(
            "SELECT id FROM issues WHERE source_measurable_id = $1 AND source_week_start = $2 AND solved_at IS NULL",
            measurable_id, week)
        if existing:
            response.status_code = 200
            return {"id": existing}
    raise HTTPException(409, "the cell's Issue kept changing; try again")
