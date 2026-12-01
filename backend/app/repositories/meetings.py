"""Meeting data access: SQL only, no rules and no HTTP."""
from datetime import datetime

import asyncpg

from app.queries import QUERY


async def get(conn, meeting_id: str):
    return await conn.fetchrow(QUERY.DEPS.MEETING_BY_ID, meeting_id)


async def list_attendees(conn, meeting_id: str):
    return await conn.fetch(QUERY.MEETINGS.ATTENDEES, meeting_id)


async def list_ratings(conn, meeting_id: str):
    return await conn.fetch(QUERY.MEETINGS.RATINGS, meeting_id)


async def list_new_todos(conn, team_id: str, since: datetime):
    return await conn.fetch(QUERY.MEETINGS.NEW_TODOS, team_id, since)


async def list_ended(conn, team_id: str):
    return await conn.fetch(QUERY.MEETINGS.ENDED, team_id)


async def get_active_id(conn, team_id: str) -> str | None:
    return await conn.fetchval(QUERY.MEETINGS.ACTIVE_ID, team_id)


async def start(
    conn,
    meeting_id: str,
    team_id: str,
    facilitator_id: str,
    section: str,
    now: datetime,
) -> bool:
    """Create the meeting and its first attendee together. False if the team already has an active meeting."""

    try:
        async with conn.transaction():
            await conn.execute(QUERY.MEETINGS.INSERT, meeting_id, team_id, facilitator_id, section, now)

            await conn.execute(QUERY.MEETINGS.ATTENDEE_INSERT, meeting_id, facilitator_id)
    except asyncpg.UniqueViolationError:  # uq_one_active_meeting
        return False

    return True


async def add_attendee_if_new(conn, meeting_id: str, user_id: str) -> None:
    await conn.execute(QUERY.MEETINGS.ATTENDEE_INSERT_IF_NEW, meeting_id, user_id)


async def is_attendee(conn, meeting_id: str, user_id: str) -> bool:
    return bool(await conn.fetchval(QUERY.MEETINGS.ATTENDEE_EXISTS, meeting_id, user_id))


async def advance(conn, meeting_id: str, section: str, now: datetime) -> None:
    await conn.execute(QUERY.MEETINGS.ADVANCE, meeting_id, section, now)


async def set_speed(conn, meeting_id: str, speed, anchor_at: datetime, anchor_seconds: float) -> None:
    await conn.execute(QUERY.MEETINGS.SET_SPEED, meeting_id, speed, anchor_at, anchor_seconds)


async def upsert_rating(conn, meeting_id: str, user_id: str, rating: int) -> None:
    await conn.execute(QUERY.MEETINGS.RATING_UPSERT, meeting_id, user_id, rating)


async def end(conn, meeting_id: str, at: datetime) -> bool:
    """False if the meeting had already ended."""

    return bool(await conn.fetchval(QUERY.MEETINGS.END, meeting_id, at))


async def store_summary(conn, meeting_id: str, summary_json: str) -> None:
    await conn.execute(QUERY.MEETINGS.STORE_SUMMARY, meeting_id, summary_json)
