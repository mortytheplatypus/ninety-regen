"""Access policy (brief 2.4) against the seeded db. Seed: u1 admin (team_lead only), u2 member of lead+sales,
u3 member of lead, u4 member of lead+ops, u5 observer on lead, u7 observer on sales."""
import pytest
from fastapi import HTTPException

from app.deps import check_team_access, get_current_user


async def status_of(conn, user_id, team_id, write=False):
    user = await get_current_user(user_id, conn)
    try:
        await check_team_access(conn, user, team_id, write)
    except HTTPException as e:
        return e.status_code
    return 200


@pytest.mark.parametrize("user_id,team_id,write,expected", [
    ("u2", "team_sales", False, 200),   # member of two teams
    ("u3", "team_sales", False, 403),   # team member, other team
    ("u3", "team_sales", True, 403),
    ("u1", "team_ops", False, 200),     # admin, not a member, still reads every team
    ("u1", "team_ops", True, 200),
    ("u4", "team_ops", True, 200),
    ("u5", "team_lead", False, 200),    # observer reads own team
    ("u5", "team_lead", True, 403),     # observer can't write
    ("u7", "team_sales", True, 403),
    ("u7", "team_lead", False, 403),    # observer, other team
    ("u2", "no_such_team", False, 404),
])
async def test_team_access(conn, user_id, team_id, write, expected):
    assert await status_of(conn, user_id, team_id, write) == expected


async def test_admin_of_another_company_is_refused(conn):
    await conn.execute("INSERT INTO companies VALUES ('co_x','Other','America/Chicago')")
    await conn.execute("INSERT INTO users VALUES ('ux','co_x','X','x@example.com','admin')")
    assert await status_of(conn, "ux", "team_lead") == 403


@pytest.mark.parametrize("header", [None, "", "nobody"])
async def test_unknown_user_is_401(conn, header):
    with pytest.raises(HTTPException) as e:
        await get_current_user(header, conn)
    assert e.value.status_code == 401
