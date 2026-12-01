"""Level 10 Meeting state machine (brief 2.5). The server owns the section and its start time; clients only render it."""
import json
from uuid import uuid4

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.schemas import AdvanceIn, MeetingState, MeetingSummary, RatingIn, SpeedIn
from app.core.clock import clock
from app.db import get_conn
from app.deps import check_team_access, get_current_user, meeting_reader, team_reader, team_writer
from app.realtime import publish
from app.report import summary_json
from app.repo import load_team
from app.rules.constants import CONCLUDE, SCORECARD, SECTION_MINUTES

router = APIRouter(prefix="/api", tags=["meetings"])


def timer_anchor_at(m: dict):
    """When the timer's current line segment began: NULL means the section start."""
    return m["timer_anchor_at"] or m["section_started_at"]


def timer_seconds(
    m: dict,
    now,
) -> float:
    """The section timer's reading: where the last segment began, plus real time since x its speed."""
    return m["timer_anchor_seconds"] + (now - timer_anchor_at(m)).total_seconds() * m["timer_speed"]


async def meeting_state(
    conn,
    meeting_id: str,
) -> dict:
    m = await conn.fetchrow("SELECT * FROM meetings WHERE id = $1", meeting_id)
    now = clock.now()
    attendees = await conn.fetch(
        "SELECT u.id, u.name, u.role FROM meeting_attendees a JOIN users u ON u.id = a.user_id "
        "WHERE a.meeting_id = $1 ORDER BY u.name", meeting_id)
    ratings = await conn.fetch("SELECT user_id, rating FROM meeting_ratings WHERE meeting_id = $1 ORDER BY user_id",
                               meeting_id)
    new_todos = await conn.fetch(
        "SELECT t.id, t.title, u.name AS owner_name FROM todos t JOIN users u ON u.id = t.owner_id "
        "WHERE t.team_id = $1 AND t.created_at >= $2 ORDER BY t.created_at, t.id", m["team_id"], m["started_at"])
    section_seconds = {section: minutes * 60 for section, minutes in SECTION_MINUTES.items()}
    return {
        **dict(m), "section": m["current_section"], "server_now": now, "section_seconds": section_seconds,
        "timer_anchor_at": timer_anchor_at(m),
        "over_time": timer_seconds(m, now) > section_seconds[m["current_section"]],
        "attendees": [dict(r) for r in attendees], "ratings": [dict(r) for r in ratings],
        "new_todos": [dict(r) for r in new_todos],
    }


async def active_state(
    conn,
    team_id: str,
) -> dict | None:
    """The team's active meeting as JSON-ready state, or None."""
    meeting_id = await conn.fetchval("SELECT id FROM meetings WHERE team_id = $1 AND ended_at IS NULL", team_id)
    return MeetingState(**await meeting_state(conn, meeting_id)).model_dump(mode="json") if meeting_id else None


async def publish_meeting(
    conn,
    team_id: str,
    **extra,
) -> dict | None:
    """Push the team's current meeting state to every open socket. Returns that state."""
    state = await active_state(conn, team_id)
    await publish(team_id, {"type": "meeting", "state": state, **extra})
    return state


def _require_active(meeting: dict) -> None:
    if meeting["ended_at"] is not None:
        raise HTTPException(409, "meeting has ended")


def _require_facilitator(
    meeting: dict,
    user: dict,
) -> None:
    if meeting["facilitator_id"] != user["id"]:
        raise HTTPException(403, "only the facilitator can do this")


@router.post(
    "/teams/{team_id}/meetings",
    status_code=201,
    response_model=MeetingState,
    summary="Start the team's meeting; the caller becomes facilitator and first attendee",
)
async def start(
    team_id: str,
    user=Depends(team_writer),
    conn=Depends(get_conn),
):
    meeting_id, now = str(uuid4()), clock.now()
    try:
        async with conn.transaction():
            await conn.execute(
                "INSERT INTO meetings (id, team_id, facilitator_id, current_section, section_started_at, started_at) "
                "VALUES ($1, $2, $3, $4, $5, $5)", meeting_id, team_id, user["id"], SCORECARD, now)
            await conn.execute("INSERT INTO meeting_attendees VALUES ($1, $2)", meeting_id, user["id"])
    except asyncpg.UniqueViolationError:  # uq_one_active_meeting
        raise HTTPException(409, "this team already has an active meeting")
    return await publish_meeting(conn, team_id)


@router.get(
    "/teams/{team_id}/meetings/active",
    response_model=MeetingState | None,
    summary="The team's active meeting, or null",
)
async def active(
    team_id: str,
    user=Depends(team_reader),
    conn=Depends(get_conn),
):
    return await active_state(conn, team_id)


@router.post(
    "/meetings/{meeting_id}/join",
    response_model=MeetingState,
    summary="Join as an attendee (anyone who can read the team; idempotent)",
)
async def join(
    meeting=Depends(meeting_reader),
    user=Depends(get_current_user),
    conn=Depends(get_conn),
):
    _require_active(meeting)
    await conn.execute("INSERT INTO meeting_attendees VALUES ($1, $2) ON CONFLICT DO NOTHING", meeting["id"], user["id"])
    return await publish_meeting(conn, meeting["team_id"])


@router.post(
    "/meetings/{meeting_id}/advance",
    response_model=MeetingState,
    summary="Facilitator moves to a section (any order); its timer restarts",
)
async def advance(
    body: AdvanceIn,
    meeting=Depends(meeting_reader),
    user=Depends(get_current_user),
    conn=Depends(get_conn),
):
    _require_facilitator(meeting, user)
    _require_active(meeting)
    if body.section != meeting["current_section"]:  # re-selecting the current section keeps its timer
        # a new section restarts the timer from 0 (the chosen speed carries over)
        await conn.execute("UPDATE meetings SET current_section = $2, section_started_at = $3, "
                           "timer_anchor_at = NULL, timer_anchor_seconds = 0 WHERE id = $1",
                           meeting["id"], body.section, clock.now())
    return await publish_meeting(conn, meeting["team_id"])


@router.post(
    "/meetings/{meeting_id}/speed",
    response_model=MeetingState,
    summary="Facilitator sets the timer speed (demo); the timer keeps its reading and changes rate",
)
async def set_speed(
    body: SpeedIn,
    meeting=Depends(meeting_reader),
    user=Depends(get_current_user),
    conn=Depends(get_conn),
):
    _require_facilitator(meeting, user)
    _require_active(meeting)
    now = clock.now()
    await conn.execute("UPDATE meetings SET timer_speed = $2, timer_anchor_at = $3, timer_anchor_seconds = $4 "
                       "WHERE id = $1", meeting["id"], body.speed, now, timer_seconds(meeting, now))
    return await publish_meeting(conn, meeting["team_id"])


@router.put(
    "/meetings/{meeting_id}/rating",
    status_code=204,
    response_class=Response,
    summary="Rate 1-10 during Conclude (attending Admins and Team Members; can change until the end)",
)
async def rate(
    body: RatingIn,
    meeting=Depends(meeting_reader),
    user=Depends(get_current_user),
    conn=Depends(get_conn),
):
    await check_team_access(conn, user, meeting["team_id"], write=True)  # observers can't rate
    if not await conn.fetchval("SELECT 1 FROM meeting_attendees WHERE meeting_id = $1 AND user_id = $2",
                               meeting["id"], user["id"]):
        raise HTTPException(403, "only attendees can rate")
    _require_active(meeting)
    if meeting["current_section"] != CONCLUDE:
        raise HTTPException(409, "ratings open in Conclude")
    await conn.execute("INSERT INTO meeting_ratings VALUES ($1, $2, $3) "
                       "ON CONFLICT (meeting_id, user_id) DO UPDATE SET rating = EXCLUDED.rating",
                       meeting["id"], user["id"], body.rating)
    await publish_meeting(conn, meeting["team_id"])


@router.post(
    "/meetings/{meeting_id}/end",
    response_model=MeetingSummary,
    summary="Facilitator ends the meeting; its summary is computed once and stored",
)
async def end(
    meeting=Depends(meeting_reader),
    user=Depends(get_current_user),
    conn=Depends(get_conn),
):
    _require_facilitator(meeting, user)
    async with conn.transaction():
        # WHERE ended_at IS NULL: a concurrent second end gets 409 instead of overwriting the first
        if not await conn.fetchval("UPDATE meetings SET ended_at = $2 WHERE id = $1 AND ended_at IS NULL RETURNING id",
                                   meeting["id"], clock.now()):
            raise HTTPException(409, "meeting has ended")
        data = await load_team(conn, meeting["team_id"])
        summary = summary_json(next(m for m in data["meetings"] if m["id"] == meeting["id"]), data)
        # Stored, not recomputed later: later score edits or solves must not change a past summary.
        await conn.execute("UPDATE meetings SET summary = $2::jsonb WHERE id = $1", meeting["id"], json.dumps(summary))
    # state is now null; ended_meeting_id tells attendees which summary to show
    await publish_meeting(conn, meeting["team_id"], ended_meeting_id=meeting["id"])
    return summary


@router.get(
    "/meetings/{meeting_id}/summary",
    response_model=MeetingSummary,
    summary="An ended meeting's stored summary",
)
async def summary(meeting=Depends(meeting_reader)):
    if meeting["summary"] is None:
        raise HTTPException(409, "meeting has no summary yet")
    return json.loads(meeting["summary"])
