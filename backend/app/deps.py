"""Who is calling, and may they touch this team? Every route gets its permission from here (brief 2.4)."""
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException
from starlette.requests import HTTPConnection

from app.auth import COOKIE, user_id_from_token
from app.core.config import CORS_ORIGINS
from app.db import get_conn
from app.rules.constants import ADMIN, OBSERVER


def origin_allowed(http: HTTPConnection) -> bool:
    """No Origin (curl, tests), the web app's origin, or the API's own (Swagger at /docs)."""
    origin = http.headers.get("origin")
    return not origin or origin in CORS_ORIGINS or urlsplit(origin).netloc == http.headers.get("host")


async def load_user(conn, user_id: str | None) -> dict:
    user = None
    if user_id:
        user = await conn.fetchrow("SELECT id, company_id, name, email, role FROM users WHERE id = $1", user_id)
    if user is None:
        raise HTTPException(401, "not signed in")
    return dict(user)


async def get_current_user(http: HTTPConnection, conn=Depends(get_conn)) -> dict:
    """The signed-in user, from `Authorization: Bearer <jwt>` or the session cookie. 401 otherwise.
    Works for HTTP requests and WebSocket handshakes alike."""
    auth = http.headers.get("authorization", "")
    token = auth[7:] if auth.lower().startswith("bearer ") else http.cookies.get(COOKIE)
    return await load_user(conn, user_id_from_token(token))


async def check_team_access(conn, user: dict, team_id: str, write: bool = False) -> None:
    """404 unknown team; 403 if the user can't read it (admins read every team in their company,
    others only their own teams); 403 on write for observers."""
    team = await conn.fetchrow(
        "SELECT t.company_id, EXISTS (SELECT 1 FROM team_memberships m "
        "  WHERE m.team_id = t.id AND m.user_id = $2) AS is_member "
        "FROM teams t WHERE t.id = $1", team_id, user["id"])
    if team is None:
        raise HTTPException(404, "team not found")
    same_company = team["company_id"] == user["company_id"]
    if not (same_company and (user["role"] == ADMIN or team["is_member"])):
        raise HTTPException(403, "no access to this team")
    if write and user["role"] == OBSERVER:
        raise HTTPException(403, "observers cannot change data")


async def team_reader(team_id: str, user=Depends(get_current_user), conn=Depends(get_conn)) -> dict:
    """Route dependency for /teams/{team_id}/... reads. Returns the current user."""
    await check_team_access(conn, user, team_id)
    return user


async def team_writer(team_id: str, user=Depends(get_current_user), conn=Depends(get_conn)) -> dict:
    """Route dependency for /teams/{team_id}/... writes. Returns the current user."""
    await check_team_access(conn, user, team_id, write=True)
    return user


async def issue_writer(issue_id: str, user=Depends(get_current_user), conn=Depends(get_conn)) -> dict:
    """Route dependency for /issues/{issue_id}/... writes: 404 unknown Issue, then the Issue's team's write check.
    Returns the Issue row (id, team_id, solved_at)."""
    issue = await conn.fetchrow("SELECT id, team_id, solved_at FROM issues WHERE id = $1", issue_id)
    if issue is None:
        raise HTTPException(404, "issue not found")
    await check_team_access(conn, user, issue["team_id"], write=True)
    return dict(issue)


async def todo_writer(todo_id: str, user=Depends(get_current_user), conn=Depends(get_conn)) -> dict:
    """Route dependency for /todos/{todo_id}/... writes: 404 unknown To-Do, then the To-Do's team's write check."""
    todo = await conn.fetchrow("SELECT id, team_id FROM todos WHERE id = $1", todo_id)
    if todo is None:
        raise HTTPException(404, "todo not found")
    await check_team_access(conn, user, todo["team_id"], write=True)
    return dict(todo)


async def meeting_reader(meeting_id: str, user=Depends(get_current_user), conn=Depends(get_conn)) -> dict:
    """Route dependency for /meetings/{meeting_id}/...: 404 unknown meeting, then the meeting's team's read check.
    Returns the meetings row; routes add the facilitator / attendee / role checks they need."""
    meeting = await conn.fetchrow("SELECT * FROM meetings WHERE id = $1", meeting_id)
    if meeting is None:
        raise HTTPException(404, "meeting not found")
    await check_team_access(conn, user, meeting["team_id"])
    return dict(meeting)
