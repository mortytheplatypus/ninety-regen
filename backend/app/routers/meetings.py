"""Level 10 Meeting endpoints (brief 2.5): thin HTTP over services/meetings."""
from fastapi import APIRouter, Depends, Response

from app.core.db import get_conn
from app.deps import check_team_access, get_current_user, meeting_reader, team_reader, team_writer
from app.schemas import AdvanceIn, EndedMeeting, MeetingState, MeetingSummary, RatingIn, SpeedIn
from app.services import meetings as meetings_service

router = APIRouter(prefix="/api", tags=["meetings"])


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
    return await meetings_service.start(conn, team_id, user["id"])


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
    return await meetings_service.active_state(conn, team_id)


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
    return await meetings_service.join(conn, meeting, user)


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
    return await meetings_service.advance(conn, meeting, user, body.section)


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
    return await meetings_service.set_speed(conn, meeting, user, body.speed)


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

    await meetings_service.rate(conn, meeting, user, body.rating)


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
    return await meetings_service.end(conn, meeting, user)


@router.get(
    "/teams/{team_id}/meetings",
    response_model=list[EndedMeeting],
    summary="The team's ended meetings, newest first",
)
async def ended(
    team_id: str,
    user=Depends(team_reader),
    conn=Depends(get_conn),
):
    return await meetings_service.list_ended(conn, team_id)


@router.get(
    "/meetings/{meeting_id}/summary",
    response_model=MeetingSummary,
    summary="An ended meeting's stored summary",
)
async def summary(meeting=Depends(meeting_reader)):
    return meetings_service.stored_summary(meeting)
