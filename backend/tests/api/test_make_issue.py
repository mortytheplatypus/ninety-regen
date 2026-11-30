"""Make it an Issue at the seed's frozen "now". m1 (team_lead, "New deals closed"): 2026-10-26 off track, no Issue;
2026-11-02 off track with open Issue i5; 2026-11-09 pending. m2 2026-11-02 on track."""
import asyncio

import pytest

from tests.api.test_reads import as_user


def path(measurable, week, team="team_lead"):
    return f"/api/teams/{team}/measurables/{measurable}/weeks/{week}/issue"


async def test_creates_issue_owned_by_clicker_then_returns_it(api):
    res = await api.post(path("m1", "2026-10-26"), headers=as_user("u4"))
    assert res.status_code == 201
    issue_id = res.json()["id"]

    open_issues = (await api.get("/api/teams/team_lead/issues", headers=as_user("u4"))).json()
    issue = next(i for i in open_issues if i["id"] == issue_id)
    assert issue["title"] == "New deals closed – week of Oct 26, 2026"
    assert issue["owner_id"] == "u4" and issue["priority"] is None
    assert issue["source"] == {"measurable_id": "m1", "measurable_name": "New deals closed", "week_start": "2026-10-26"}

    again = await api.post(path("m1", "2026-10-26"), headers=as_user("u3"))
    assert (again.status_code, again.json()["id"]) == (200, issue_id)


async def test_custom_title_is_used_and_blank_or_missing_falls_back(api):
    res = await api.post(path("m1", "2026-10-26"), json={"title": "  Pipeline review  "}, headers=as_user("u4"))
    assert res.status_code == 201
    issues = (await api.get("/api/teams/team_lead/issues", headers=as_user("u4"))).json()
    assert next(i for i in issues if i["id"] == res.json()["id"])["title"] == "Pipeline review"

    # a custom title on a cell that already has an open Issue returns that Issue untouched
    again = await api.post(path("m1", "2026-10-26"), json={"title": "Other"}, headers=as_user("u4"))
    assert (again.status_code, again.json()["id"]) == (200, res.json()["id"])

    assert (await api.post(path("m1", "2026-10-19"), json={"title": "   "}, headers=as_user("u4"))).status_code == 422
    assert (await api.post(path("m1", "2026-10-19"), json={"title": "x" * 201}, headers=as_user("u4"))).status_code == 422


async def test_existing_seeded_issue_is_returned(api):
    res = await api.post(path("m1", "2026-11-02"), headers=as_user("u3"))
    assert (res.status_code, res.json()) == (200, {"id": "i5"})


async def test_solved_issue_does_not_block_a_new_one(api):
    await api.post("/api/issues/i5/solve", json={"note": "done"}, headers=as_user("u3"))
    res = await api.post(path("m1", "2026-11-02"), headers=as_user("u3"))
    assert res.status_code == 201 and res.json()["id"] != "i5"


@pytest.mark.parametrize("measurable, week", [("m2", "2026-11-02"), ("m1", "2026-11-09")])
async def test_on_track_or_pending_cell_is_409(api, measurable, week):
    assert (await api.post(path(measurable, week), headers=as_user("u3"))).status_code == 409


async def test_observer_and_other_team_are_403(api):
    assert (await api.post(path("m1", "2026-10-26"), headers=as_user("u5"))).status_code == 403
    assert (await api.post(path("m1", "2026-10-26"), headers=as_user("u6"))).status_code == 403


async def test_bad_cell(api):
    assert (await api.post(path("m6", "2026-10-26"), headers=as_user("u1"))).status_code == 404  # m6 is team_sales'
    assert (await api.post(path("m1", "2026-10-27"), headers=as_user("u3"))).status_code == 422  # not a Monday


async def test_concurrent_requests_return_one_issue(live_api):
    # Brief: required test. Real pool, real commits: 10 requests race on the same cell.
    responses = await asyncio.gather(*[
        live_api.post(path("m1", "2026-10-26"), headers=as_user(user)) for user in ["u3", "u4"] * 5])
    assert sorted(r.status_code for r in responses) == [200] * 9 + [201]
    assert len({r.json()["id"] for r in responses}) == 1

    open_issues = (await live_api.get("/api/teams/team_lead/issues", headers=as_user("u3"))).json()
    assert sum(1 for i in open_issues if i["source"] and i["source"]["week_start"] == "2026-10-26") == 1
