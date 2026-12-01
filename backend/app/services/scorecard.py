"""Scorecard business logic: rules, repository calls, then publish. Raises ServiceError, never HTTPException."""
from datetime import date
from uuid import uuid4

from app.core.clock import clock
from app.errors import ErrorKind, ServiceError
from app.realtime import publish_changed
from app.repo import goal_from_row  # shortcut: moves with the teams-reads slice
from app.repositories import scorecard as scorecard_repo
from app.rules.business import measurable_status
from app.rules.constants import OFF_TRACK
from app.rules.time import last_13_weeks


async def _check_cell(conn, team_id: str, measurable_id: str, week: date) -> None:
    """NOT_FOUND if the Measurable isn't this team's; INVALID unless week is one of the 13 Mondays on the Scorecard."""

    if not await scorecard_repo.measurable_on_team(conn, measurable_id, team_id):
        raise ServiceError(ErrorKind.NOT_FOUND, "measurable not found on this team")

    if week not in last_13_weeks(clock.now()):
        raise ServiceError(ErrorKind.INVALID, "week must be a Monday within the Scorecard's 13 weeks")


async def put_score(conn, team_id: str, measurable_id: str, week: date, value) -> None:
    await _check_cell(conn, team_id, measurable_id, week)

    await scorecard_repo.upsert_score(conn, measurable_id, week, value)

    await publish_changed(team_id, "scorecard")


async def delete_score(conn, team_id: str, measurable_id: str, week: date) -> None:
    await _check_cell(conn, team_id, measurable_id, week)

    # value is NOT NULL, so clearing a score means deleting its row
    await scorecard_repo.delete_score(conn, measurable_id, week)

    await publish_changed(team_id, "scorecard")


async def make_issue(
    conn,
    team_id: str,
    measurable_id: str,
    week: date,
    owner_id: str,
    title: str | None,
) -> tuple[str, bool]:
    """(issue id, created). created is False when the cell's unsolved Issue already existed."""

    await _check_cell(conn, team_id, measurable_id, week)

    m = await scorecard_repo.get_measurable_goal(conn, measurable_id)

    value = await scorecard_repo.get_score_value(conn, measurable_id, week)

    # Recomputed here, never trusted from the client.
    if measurable_status(goal_from_row(m), value, week, clock.now()) != OFF_TRACK:
        raise ServiceError(ErrorKind.CONFLICT, "only an off-track cell can be made an Issue")

    # The caller may name the Issue; otherwise the default. (An already-open Issue for the cell is returned as is.)
    title = title or f"{m['name']} – week of {week.strftime('%b')} {week.day}, {week.year}"

    # Duplicate-free under concurrency: the partial unique index uq_open_measurable_issue allows one unsolved
    # Issue per cell. A racing insert waits for the winner's commit, then DO NOTHING; each statement here runs
    # in its own READ COMMITTED snapshot, so the follow-up SELECT sees the winner's row. Loop in case that
    # Issue gets solved in between (then the next insert succeeds).
    for _ in range(3):
        new_id = await scorecard_repo.insert_issue_from_cell(
            conn,
            str(uuid4()),
            team_id,
            title,
            owner_id,
            clock.now(),
            measurable_id,
            week,
        )

        if new_id:
            await publish_changed(team_id, "scorecard", "issues")

            return new_id, True

        existing = await scorecard_repo.open_issue_for_cell(conn, measurable_id, week)

        if existing:
            return existing, False

    raise ServiceError(ErrorKind.CONFLICT, "the cell's Issue kept changing; try again")
