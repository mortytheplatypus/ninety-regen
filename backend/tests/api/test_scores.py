"""Score editing at the seed's frozen "now": current week 2026-11-09, window starts 2026-08-17."""
import pytest

from tests.api.test_reads import as_user

M1 = "/api/teams/team_lead/measurables/m1/scores"  # goal: at least 10


async def m1_cell(api, week):
    body = (await api.get("/api/teams/team_lead/scorecard", headers=as_user("u3"))).json()
    m1 = next(m for m in body["measurables"] if m["id"] == "m1")
    return next(c for c in m1["cells"] if c["week"] == week)


async def test_set_then_clear_score_flips_status(api):
    assert (await m1_cell(api, "2026-11-02"))["status"] == "off_track"

    res = await api.put(f"{M1}/2026-11-02", json={"value": 12.5}, headers=as_user("u3"))
    assert res.status_code == 204
    assert await m1_cell(api, "2026-11-02") == {"week": "2026-11-02", "value": 12.5, "status": "on_track", "open_issue_id": "i5"}

    # last save wins
    await api.put(f"{M1}/2026-11-02", json={"value": 3}, headers=as_user("u3"))
    assert (await m1_cell(api, "2026-11-02"))["value"] == 3

    assert (await api.delete(f"{M1}/2026-11-09", headers=as_user("u3"))).status_code == 204  # nothing to clear: still 204
    await api.put(f"{M1}/2026-11-09", json={"value": 10}, headers=as_user("u3"))
    assert (await m1_cell(api, "2026-11-09"))["status"] == "on_track"
    assert (await api.delete(f"{M1}/2026-11-09", headers=as_user("u3"))).status_code == 204
    assert await m1_cell(api, "2026-11-09") == {"week": "2026-11-09", "value": None, "status": "pending", "open_issue_id": None}


async def test_observer_cannot_edit_score(api):
    # u5 is an observer on team_lead (brief: required test)
    assert (await api.put(f"{M1}/2026-11-02", json={"value": 12}, headers=as_user("u5"))).status_code == 403
    assert (await api.delete(f"{M1}/2026-11-02", headers=as_user("u5"))).status_code == 403


async def test_other_team_cannot_edit_score(api):
    # u6 is only on team_sales
    assert (await api.put(f"{M1}/2026-11-02", json={"value": 12}, headers=as_user("u6"))).status_code == 403


@pytest.mark.parametrize("week", ["2026-11-03", "2026-08-10", "2026-11-16", "not-a-date"])
async def test_week_outside_scorecard_is_422(api, week):
    # not a Monday / before the 13 weeks / a future week / garbage
    assert (await api.put(f"{M1}/{week}", json={"value": 1}, headers=as_user("u3"))).status_code == 422


@pytest.mark.parametrize("body", [{}, {"value": None}, {"value": "abc"}, {"value": "NaN"}, {"value": "Infinity"}])
async def test_bad_value_is_422(api, body):
    assert (await api.put(f"{M1}/2026-11-02", json=body, headers=as_user("u3"))).status_code == 422


async def test_measurable_from_another_team_is_404(api):
    # m6 belongs to team_sales; u1 (admin) can write team_lead, but m6 isn't on it
    path = "/api/teams/team_lead/measurables/m6/scores/2026-11-02"
    assert (await api.put(path, json={"value": 1}, headers=as_user("u1"))).status_code == 404
