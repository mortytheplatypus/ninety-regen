"""Issue writes at the seed's frozen "now" (2026-11-11T15:00Z). u3 = team_lead member, u5 = team_lead observer."""
import pytest

from tests.api.test_reads import as_user


async def issues(api, state="open"):
    return (await api.get(f"/api/teams/team_lead/issues?state={state}", headers=as_user("u3"))).json()


async def test_create_issue_owned_by_caller(api):
    res = await api.post("/api/teams/team_lead/issues", json={"title": "  New problem  ", "priority": 3}, headers=as_user("u3"))
    assert res.status_code == 201
    new = next(i for i in await issues(api) if i["id"] == res.json()["id"])
    assert (new["title"], new["owner_id"], new["priority"], new["created_at"]) == ("New problem", "u3", 3, "2026-11-11T15:00:00Z")
    assert new["source"] is None and new["solved_at"] is None


@pytest.mark.parametrize("body", [{}, {"title": "   "}, {"title": "x" * 201}, {"title": "ok", "priority": 0}, {"title": "ok", "priority": 6}])
async def test_create_issue_validation(api, body):
    assert (await api.post("/api/teams/team_lead/issues", json=body, headers=as_user("u3"))).status_code == 422


async def test_set_and_clear_priority_changes_issue_order(api):
    assert [i["id"] for i in await issues(api)] == ["i2", "i1", "i5", "i3", "i4"]
    assert (await api.patch("/api/issues/i4", json={"priority": 5}, headers=as_user("u3"))).status_code == 204
    assert [i["id"] for i in await issues(api)][-1] != "i4"
    assert (await api.patch("/api/issues/i2", json={"priority": None}, headers=as_user("u3"))).status_code == 204
    assert [i["id"] for i in await issues(api)][-1] == "i2"


@pytest.mark.parametrize("body", [{}, {"priority": 9}])
async def test_priority_validation(api, body):
    assert (await api.patch("/api/issues/i4", json=body, headers=as_user("u3"))).status_code == 422


async def test_priority_of_solved_issue_is_409(api):
    assert (await api.patch("/api/issues/i6", json={"priority": 1}, headers=as_user("u3"))).status_code == 409


async def test_solve_then_solve_again_is_409(api):
    res = await api.post("/api/issues/i1/solve", json={"note": " Hired two recruiters "}, headers=as_user("u3"))
    assert res.status_code == 204
    assert "i1" not in [i["id"] for i in await issues(api)]
    solved = next(i for i in await issues(api, "solved") if i["id"] == "i1")
    assert (solved["solved_at"], solved["resolution_note"]) == ("2026-11-11T15:00:00Z", "Hired two recruiters")

    assert (await api.post("/api/issues/i1/solve", json={"note": "again"}, headers=as_user("u3"))).status_code == 409


async def test_solve_needs_a_note(api):
    assert (await api.post("/api/issues/i1/solve", json={"note": "  "}, headers=as_user("u3"))).status_code == 422


@pytest.mark.parametrize("method, path, body", [
    ("post", "/api/teams/team_lead/issues", {"title": "x"}),
    ("patch", "/api/issues/i1", {"priority": 1}),
    ("post", "/api/issues/i1/solve", {"note": "x"}),
])
async def test_observer_cannot_write_issues(api, method, path, body):
    assert (await api.request(method, path, json=body, headers=as_user("u5"))).status_code == 403


async def test_issue_on_another_team_is_403(api):
    # i8 is team_sales; u3 is only on team_lead
    assert (await api.post("/api/issues/i8/solve", json={"note": "x"}, headers=as_user("u3"))).status_code == 403
    assert (await api.patch("/api/issues/i8", json={"priority": 1}, headers=as_user("u3"))).status_code == 403


async def test_unknown_issue_is_404(api):
    assert (await api.post("/api/issues/nope/solve", json={"note": "x"}, headers=as_user("u3"))).status_code == 404
