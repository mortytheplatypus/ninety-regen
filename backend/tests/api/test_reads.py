"""Team page reads over HTTP, at the seed's frozen "now" (2026-11-11 09:00 Chicago)."""
import pytest

from app.auth import make_token

TEAM_SECTIONS = ["scorecard", "issues", "issues?state=solved", "todos", "rocks", "members"]


def as_user(user_id):
    """Signed in as user_id: a real session token, sent as a Bearer header."""
    return {"Authorization": f"Bearer {make_token(user_id)}"}


async def test_me_lists_own_teams_or_all_for_admin(api):
    r = await api.get("/api/me", headers=as_user("u2"))
    assert r.status_code == 200
    assert r.json()["role"] == "team_member"
    assert r.json()["email"] == "blake@acme.test"
    assert [t["id"] for t in r.json()["teams"]] == ["team_lead", "team_sales"]  # by name: Leadership, Sales

    admin_teams = (await api.get("/api/me", headers=as_user("u1"))).json()["teams"]
    assert {t["id"] for t in admin_teams} == {"team_lead", "team_sales", "team_ops"}


async def test_users_needs_sign_in_and_hides_emails(api):
    assert (await api.get("/api/users")).status_code == 401
    users = (await api.get("/api/users", headers=as_user("u5"))).json()
    assert [u["id"] for u in users][:3] == ["u1", "u2", "u3"] and len(users) == 9
    assert set(users[0]) == {"id", "name", "role"}  # no emails


async def test_no_user_is_401(api):
    assert (await api.get("/api/me")).status_code == 401
    assert (await api.get("/api/teams/team_lead/scorecard")).status_code == 401


@pytest.mark.parametrize("section", TEAM_SECTIONS)
async def test_team_member_cannot_read_another_team(api, section):
    # u3 is only on team_lead
    assert (await api.get(f"/api/teams/team_sales/{section}", headers=as_user("u3"))).status_code == 403


@pytest.mark.parametrize("section", TEAM_SECTIONS)
async def test_observer_and_admin_can_read(api, section):
    assert (await api.get(f"/api/teams/team_lead/{section}", headers=as_user("u5"))).status_code == 200
    assert (await api.get(f"/api/teams/team_ops/{section}", headers=as_user("u1"))).status_code == 200


async def test_unknown_team_is_404(api):
    assert (await api.get("/api/teams/nope/scorecard", headers=as_user("u1"))).status_code == 404


async def test_scorecard(api):
    body = (await api.get("/api/teams/team_lead/scorecard", headers=as_user("u3"))).json()
    assert len(body["weeks"]) == 13
    assert (body["weeks"][0], body["last_closed_week"], body["current_week"]) == ("2026-08-17", "2026-11-02", "2026-11-09")

    m1 = next(m for m in body["measurables"] if m["id"] == "m1")
    assert m1["owner_name"] and m1["goal"] == {"type": "at_least", "value": 10, "min": None, "max": None}
    cells = {c["week"]: c for c in m1["cells"]}
    assert cells["2026-11-09"]["status"] == "pending"
    assert cells["2026-11-02"]["status"] == "off_track"
    assert cells["2026-11-02"]["open_issue_id"] == "i5"  # seeded Issue made from this cell


async def test_issues(api):
    open_ = (await api.get("/api/teams/team_lead/issues", headers=as_user("u3"))).json()
    assert [i["id"] for i in open_] == ["i2", "i1", "i5", "i3", "i4"]
    i5 = next(i for i in open_ if i["id"] == "i5")
    assert i5["source"] == {"measurable_id": "m1", "measurable_name": i5["source"]["measurable_name"],
                            "week_start": "2026-11-02"}

    solved = (await api.get("/api/teams/team_lead/issues?state=solved", headers=as_user("u3"))).json()
    assert {i["id"] for i in solved} == {"i6", "i7"}
    assert all(i["solved_at"] and i["resolution_note"] for i in solved)

    assert (await api.get("/api/teams/team_lead/issues?state=bogus", headers=as_user("u3"))).status_code == 422


async def test_todos(api):
    body = (await api.get("/api/teams/team_lead/todos", headers=as_user("u3"))).json()
    assert sorted(t["id"] for t in body["todos"] if t["overdue"]) == ["t12", "t31"]
    assert body["completion_week"] == "2026-11-02"
    assert body["completion"] == {"due": 10, "done": 9, "rate_percent": 90, "meets_target": True}
    done_flags = [t["done_at"] is not None for t in body["todos"]]
    assert done_flags == sorted(done_flags)  # open ones first


async def test_rocks(api):
    rocks = {r["id"]: r for r in (await api.get("/api/teams/team_lead/rocks", headers=as_user("u3"))).json()}
    assert set(rocks) == {"r1", "r2", "r3", "r4", "r5"}
    assert (rocks["r2"]["status"], rocks["r2"]["progress_percent"]) == ("off_track", 13)
    assert any(m["past_due"] for m in rocks["r2"]["milestones"])
    due_dates = [m["due_date"] for m in rocks["r2"]["milestones"]]
    assert due_dates == sorted(due_dates)
