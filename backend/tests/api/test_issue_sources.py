"""Issues made from an off-track Rock or an unfinished To-Do, at the seed's frozen "now". team_lead: r2 off track
(past-due Milestone), r4 off track (seeded), r1 on track, r3 complete; t12 not done, t1 done; u5 is an observer."""
import pytest

from tests.api.test_reads import as_user


async def open_issues(api, user="u3"):
    return {i["id"]: i for i in (await api.get("/api/teams/team_lead/issues", headers=as_user(user))).json()}


async def test_off_track_rock_can_have_several_issues(api):
    first = await api.post("/api/teams/team_lead/rocks/r2/issues", json={"title": "Source candidates"}, headers=as_user("u4"))
    second = await api.post("/api/teams/team_lead/rocks/r2/issues", headers=as_user("u4"))
    assert (first.status_code, second.status_code) == (201, 201) and first.json()["id"] != second.json()["id"]

    issues = await open_issues(api)
    assert issues[first.json()["id"]]["title"] == "Source candidates"
    assert issues[second.json()["id"]]["title"] == "Hire VP of Sales – off track"
    assert issues[first.json()["id"]]["source_rock"] == {"rock_id": "r2", "rock_title": "Hire VP of Sales"}
    assert issues[first.json()["id"]]["owner_id"] == "u4" and issues[first.json()["id"]]["source"] is None


@pytest.mark.parametrize("rock", ["r1", "r3"])
async def test_on_track_or_complete_rock_is_409(api, rock):
    assert (await api.post(f"/api/teams/team_lead/rocks/{rock}/issues", headers=as_user("u3"))).status_code == 409


async def test_rock_issue_access_rules(api):
    assert (await api.post("/api/teams/team_lead/rocks/r2/issues", headers=as_user("u5"))).status_code == 403  # observer
    assert (await api.post("/api/teams/team_lead/rocks/r2/issues", headers=as_user("u6"))).status_code == 403  # other team
    assert (await api.post("/api/teams/team_lead/rocks/nope/issues", headers=as_user("u3"))).status_code == 404
    assert (await api.post("/api/teams/team_sales/rocks/r2/issues", headers=as_user("u6"))).status_code == 404  # r2 isn't Sales'
    assert (await api.post("/api/teams/team_lead/rocks/r2/issues", json={"title": "  "}, headers=as_user("u3"))).status_code == 422


async def test_unfinished_todo_can_become_issues_done_one_cannot(api):
    first = await api.post("/api/todos/t12/issues", headers=as_user("u3"))
    second = await api.post("/api/todos/t12/issues", json={"title": "Why is this late?"}, headers=as_user("u3"))
    assert (first.status_code, second.status_code) == (201, 201)

    issues = await open_issues(api)
    assert issues[second.json()["id"]]["title"] == "Why is this late?"
    assert issues[first.json()["id"]]["title"].startswith("To-Do not done: ")
    assert issues[first.json()["id"]]["source_todo"]["todo_id"] == "t12"

    assert (await api.post("/api/todos/t1/issues", headers=as_user("u3"))).status_code == 409  # already done
    assert (await api.post("/api/todos/t12/issues", headers=as_user("u5"))).status_code == 403  # observer
    assert (await api.post("/api/todos/nope/issues", headers=as_user("u3"))).status_code == 404
