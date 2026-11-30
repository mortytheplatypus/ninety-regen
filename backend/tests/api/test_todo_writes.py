"""To-Do writes at the seed's frozen "now" (2026-11-11T15:00Z = Nov 11 Chicago).
team_lead: u1 admin, u2-u4 team members, u5 observer. u6 is on team_sales only."""
from datetime import datetime, timezone

import pytest

from app.core.clock import clock
from tests.api.test_reads import as_user


async def todos(api):
    return (await api.get("/api/teams/team_lead/todos", headers=as_user("u3"))).json()["todos"]


async def test_add_todo_to_issue(api):
    res = await api.post("/api/issues/i1/todos", json={"title": " Call recruiter ", "owner_id": "u2"}, headers=as_user("u3"))
    assert res.status_code == 201
    todo = next(t for t in await todos(api) if t["id"] == res.json()["id"])
    assert (todo["title"], todo["owner_id"], todo["due_date"]) == ("Call recruiter", "u2", "2026-11-18")
    assert (todo["source_issue_id"], todo["done_at"], todo["overdue"]) == ("i1", None, False)


@pytest.mark.parametrize("owner", ["u5", "u6", "nobody"])  # observer / not on the team / unknown
async def test_owner_must_be_team_admin_or_member(api, owner):
    res = await api.post("/api/issues/i1/todos", json={"title": "x", "owner_id": owner}, headers=as_user("u3"))
    assert res.status_code == 422


async def test_admin_on_the_team_can_own(api):
    res = await api.post("/api/issues/i1/todos", json={"title": "x", "owner_id": "u1"}, headers=as_user("u3"))
    assert res.status_code == 201


async def test_blank_title_is_422(api):
    res = await api.post("/api/issues/i1/todos", json={"title": "  ", "owner_id": "u2"}, headers=as_user("u3"))
    assert res.status_code == 422


async def test_due_date_uses_chicago_date_on_sunday_night(api, monkeypatch):
    # Sunday Nov 15, 23:59:59 in Chicago is already Monday Nov 16 in UTC: due is Nov 22, not Nov 23.
    monkeypatch.setattr(clock, "base", datetime(2026, 11, 16, 5, 59, 59, tzinfo=timezone.utc))
    res = await api.post("/api/issues/i1/todos", json={"title": "x", "owner_id": "u2"}, headers=as_user("u3"))
    todo = next(t for t in await todos(api) if t["id"] == res.json()["id"])
    assert todo["due_date"] == "2026-11-22"


async def test_mark_done_and_undo(api):
    # t12 is open and overdue (due Nov 1)
    assert (await api.post("/api/todos/t12/done", headers=as_user("u3"))).status_code == 204
    t12 = next(t for t in await todos(api) if t["id"] == "t12")
    assert (t12["done_at"], t12["overdue"]) == ("2026-11-11T15:00:00Z", False)

    assert (await api.delete("/api/todos/t12/done", headers=as_user("u3"))).status_code == 204
    t12 = next(t for t in await todos(api) if t["id"] == "t12")
    assert (t12["done_at"], t12["overdue"]) == (None, True)


async def test_marking_done_twice_keeps_first_time(api):
    before = next(t for t in await todos(api) if t["id"] == "t1")["done_at"]
    await api.post("/api/todos/t1/done", headers=as_user("u3"))
    assert next(t for t in await todos(api) if t["id"] == "t1")["done_at"] == before


@pytest.mark.parametrize("method, path, body", [
    ("post", "/api/issues/i1/todos", {"title": "x", "owner_id": "u2"}),
    ("post", "/api/todos/t12/done", None),
    ("delete", "/api/todos/t12/done", None),
])
async def test_observer_cannot_write_todos(api, method, path, body):
    assert (await api.request(method, path, json=body, headers=as_user("u5"))).status_code == 403


async def test_other_team_and_unknown(api):
    assert (await api.post("/api/todos/t40/done", headers=as_user("u3"))).status_code == 403  # t40 is team_sales'
    assert (await api.post("/api/issues/i8/todos", json={"title": "x", "owner_id": "u6"}, headers=as_user("u3"))).status_code == 403
    assert (await api.post("/api/todos/nope/done", headers=as_user("u3"))).status_code == 404
