"""Scorecard writes (brief 2.5): set or clear one week's score. Last save wins."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.schemas import ScoreIn
from app.core.clock import clock
from app.db import get_conn
from app.deps import team_writer
from app.rules.time import last_13_weeks

router = APIRouter(prefix="/api", tags=["scorecard"])

SCORE_PATH = "/teams/{team_id}/measurables/{measurable_id}/scores/{week}"


async def _check_cell(conn, team_id: str, measurable_id: str, week: date) -> None:
    """404 if the Measurable isn't this team's; 422 unless week is one of the 13 Mondays on the Scorecard."""
    if not await conn.fetchval("SELECT 1 FROM measurables WHERE id = $1 AND team_id = $2", measurable_id, team_id):
        raise HTTPException(404, "measurable not found on this team")
    if week not in last_13_weeks(clock.now()):
        raise HTTPException(422, "week must be a Monday within the Scorecard's 13 weeks")


@router.put(SCORE_PATH, status_code=204, response_class=Response, summary="Set a week's score (upsert)")
async def put_score(team_id: str, measurable_id: str, week: date, body: ScoreIn,
                    user=Depends(team_writer), conn=Depends(get_conn)):
    await _check_cell(conn, team_id, measurable_id, week)
    await conn.execute(
        "INSERT INTO measurable_scores VALUES ($1, $2, $3) "
        "ON CONFLICT (measurable_id, week_start) DO UPDATE SET value = EXCLUDED.value",
        measurable_id, week, body.value)


@router.delete(SCORE_PATH, status_code=204, response_class=Response, summary="Clear a week's score")
async def delete_score(team_id: str, measurable_id: str, week: date,
                       user=Depends(team_writer), conn=Depends(get_conn)):
    await _check_cell(conn, team_id, measurable_id, week)
    # value is NOT NULL, so clearing a score means deleting its row
    await conn.execute("DELETE FROM measurable_scores WHERE measurable_id = $1 AND week_start = $2", measurable_id, week)
