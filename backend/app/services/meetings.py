"""Level 10 Meeting state machine (brief 2.5). The server owns the section and its start time; clients only render
it. Raises ServiceError, never HTTPException."""
import json
from uuid import uuid4

from app.core.clock import clock
from app.errors import ErrorKind, ServiceError
from app.core.realtime import publish
from app.report import summary_json
from app.repositories.teams import load_team
from app.repositories import meetings as meetings_repo
from app.rules.constants import CONCLUDE, SCORECARD, SECTION_MINUTES
from app.schemas import MeetingState


def timer_anchor_at(m: dict):
    """When the timer's current line segment began: NULL means the section start."""

    return m["timer_anchor_at"] or m["section_started_at"]


def timer_seconds(m: dict, now) -> float:
    """The section timer's reading: where the last segment began, plus real time since x its speed."""

    return m["timer_anchor_seconds"] + (now - timer_anchor_at(m)).total_seconds() * m["timer_speed"]


def _require_active(meeting: dict) -> None:
    if meeting["ended_at"] is not None:
        raise ServiceError(ErrorKind.CONFLICT, "meeting has ended")


def _require_facilitator(meeting: dict, user: dict) -> None:
    if meeting["facilitator_id"] != user["id"]:
        raise ServiceError(ErrorKind.FORBIDDEN, "only the facilitator can do this")


async def meeting_state(conn, meeting_id: str) -> dict:
    m = await meetings_repo.get(conn, meeting_id)

    now = clock.now()

    attendees = await meetings_repo.list_attendees(conn, meeting_id)

    ratings = await meetings_repo.list_ratings(conn, meeting_id)

    new_todos = await meetings_repo.list_new_todos(conn, m["team_id"], m["started_at"])

    section_seconds = {section: minutes * 60 for section, minutes in SECTION_MINUTES.items()}

    return {
        **dict(m), "section": m["current_section"], "server_now": now, "section_seconds": section_seconds,
        "timer_anchor_at": timer_anchor_at(m),
        "over_time": timer_seconds(m, now) > section_seconds[m["current_section"]],
        "attendees": [dict(r) for r in attendees], "ratings": [dict(r) for r in ratings],
        "new_todos": [dict(r) for r in new_todos],
    }


async def active_state(conn, team_id: str) -> dict | None:
    """The team's active meeting as JSON-ready state, or None."""

    meeting_id = await meetings_repo.get_active_id(conn, team_id)

    return MeetingState(**await meeting_state(conn, meeting_id)).model_dump(mode="json") if meeting_id else None


async def list_ended(conn, team_id: str) -> list[dict]:
    """The team's ended meetings, newest first."""

    return [dict(r) for r in await meetings_repo.list_ended(conn, team_id)]


async def publish_meeting(conn, team_id: str, **extra) -> dict | None:
    """Push the team's current meeting state to every open socket. Returns that state."""

    state = await active_state(conn, team_id)

    await publish(team_id, {"type": "meeting", "state": state, **extra})

    return state


async def start(conn, team_id: str, facilitator_id: str) -> dict | None:
    if not await meetings_repo.start(conn, str(uuid4()), team_id, facilitator_id, SCORECARD, clock.now()):
        raise ServiceError(ErrorKind.CONFLICT, "this team already has an active meeting")

    return await publish_meeting(conn, team_id)


async def join(conn, meeting: dict, user: dict) -> dict | None:
    _require_active(meeting)

    await meetings_repo.add_attendee_if_new(conn, meeting["id"], user["id"])

    return await publish_meeting(conn, meeting["team_id"])


async def advance(conn, meeting: dict, user: dict, section: str) -> dict | None:
    _require_facilitator(meeting, user)

    _require_active(meeting)

    if section != meeting["current_section"]:  # re-selecting the current section keeps its timer
        # a new section restarts the timer from 0 (the chosen speed carries over)
        await meetings_repo.advance(conn, meeting["id"], section, clock.now())

    return await publish_meeting(conn, meeting["team_id"])


async def set_speed(conn, meeting: dict, user: dict, speed) -> dict | None:
    _require_facilitator(meeting, user)

    _require_active(meeting)

    now = clock.now()

    await meetings_repo.set_speed(conn, meeting["id"], speed, now, timer_seconds(meeting, now))

    return await publish_meeting(conn, meeting["team_id"])


async def rate(conn, meeting: dict, user: dict, rating: int) -> None:
    if not await meetings_repo.is_attendee(conn, meeting["id"], user["id"]):
        raise ServiceError(ErrorKind.FORBIDDEN, "only attendees can rate")

    _require_active(meeting)

    if meeting["current_section"] != CONCLUDE:
        raise ServiceError(ErrorKind.CONFLICT, "ratings open in Conclude")

    await meetings_repo.upsert_rating(conn, meeting["id"], user["id"], rating)

    await publish_meeting(conn, meeting["team_id"])


async def end(conn, meeting: dict, user: dict) -> dict:
    _require_facilitator(meeting, user)

    async with conn.transaction():
        # WHERE ended_at IS NULL: a concurrent second end gets CONFLICT instead of overwriting the first
        if not await meetings_repo.end(conn, meeting["id"], clock.now()):
            raise ServiceError(ErrorKind.CONFLICT, "meeting has ended")

        data = await load_team(conn, meeting["team_id"])

        summary = summary_json(next(m for m in data["meetings"] if m["id"] == meeting["id"]), data)

        # Stored, not recomputed later: later score edits or solves must not change a past summary.
        await meetings_repo.store_summary(conn, meeting["id"], json.dumps(summary))

    # state is now null; ended_meeting_id tells attendees which summary to show
    await publish_meeting(conn, meeting["team_id"], ended_meeting_id=meeting["id"])

    return summary


def stored_summary(meeting: dict) -> dict:
    if meeting["summary"] is None:
        raise ServiceError(ErrorKind.CONFLICT, "meeting has no summary yet")

    return json.loads(meeting["summary"])
