"""Issue business logic: rules, repository calls, then publish. Raises ServiceError, never HTTPException."""
from uuid import uuid4

from app.core.clock import clock
from app.errors import ErrorKind, ServiceError
from app.realtime import publish_changed
from app.repo import load_team  # shortcut: moves to repositories/ with the teams-reads slice
from app.repositories import issues as issues_repo
from app.rules.business import rock_status
from app.rules.constants import OFF_TRACK
from app.rules.time import company_today


async def create(conn, team_id: str, owner_id: str, title: str, priority: int | None) -> str:
    issue_id = str(uuid4())

    await issues_repo.insert(conn, issue_id, team_id, title, owner_id, priority, clock.now())

    await publish_changed(team_id, "issues")

    return issue_id


async def make_from_rock(conn, team_id: str, rock_id: str, owner_id: str, title: str | None) -> str:
    data = await load_team(conn, team_id)

    rock = next((r for r in data["rocks"] if r["id"] == rock_id), None)

    if rock is None:
        raise ServiceError(ErrorKind.NOT_FOUND, "rock not found")

    milestones = [m for m in data["milestones"] if m["rock_id"] == rock_id]

    if rock_status(rock["status"], milestones, company_today(clock.now())) != OFF_TRACK:
        raise ServiceError(ErrorKind.CONFLICT, "only an off-track Rock can be made an Issue")

    issue_id = str(uuid4())

    await issues_repo.insert_from_rock(
        conn,
        issue_id,
        team_id,
        title or f"{rock['title']} – off track",
        owner_id,
        clock.now(),
        rock_id,
    )

    await publish_changed(team_id, "issues")

    return issue_id


async def make_from_todo(conn, todo: dict, owner_id: str, title: str | None) -> str:
    row = await issues_repo.get_todo_title_and_done(conn, todo["id"])

    if row["done_at"] is not None:
        raise ServiceError(ErrorKind.CONFLICT, "only a To-Do that isn't done can be made an Issue")

    issue_id = str(uuid4())

    await issues_repo.insert_from_todo(
        conn,
        issue_id,
        todo["team_id"],
        title or f"To-Do not done: {row['title']}",
        owner_id,
        clock.now(),
        todo["id"],
    )

    await publish_changed(todo["team_id"], "issues")

    return issue_id


async def set_priority(conn, issue: dict, priority: int | None) -> None:
    if not await issues_repo.set_priority(conn, issue["id"], priority):
        raise ServiceError(ErrorKind.CONFLICT, "issue is already solved")

    await publish_changed(issue["team_id"], "issues")


async def solve(conn, issue: dict, note: str) -> None:
    if not await issues_repo.solve(conn, issue["id"], clock.now(), note):
        raise ServiceError(ErrorKind.CONFLICT, "issue is already solved")

    await publish_changed(issue["team_id"], "issues", "scorecard")  # a solved Issue frees its Scorecard cell
