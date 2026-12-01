"""Meeting state machine at the seed's frozen "now". team_lead: u1 admin, u2-u4 team members, u5 observer;
u6 is on team_sales only. Seeded meetings (mt1, mt2) are all ended."""
from datetime import timedelta

from app.core.clock import clock
from app.report import build_report
from tests.api.test_reads import as_user


async def start(api, user="u3"):
    return await api.post("/api/teams/team_lead/meetings", headers=as_user(user))


async def act(api, meeting_id, action, user, **body):
    return await api.post(f"/api/meetings/{meeting_id}/{action}", json=body or None, headers=as_user(user))


async def test_start_makes_caller_facilitator_and_only_one_active(api):
    res = await start(api)
    assert res.status_code == 201
    state = res.json()
    assert (state["facilitator_id"], state["section"], state["over_time"]) == ("u3", "scorecard", False)
    assert [a["id"] for a in state["attendees"]] == ["u3"]
    assert state["section_seconds"] == {"scorecard": 300, "ids": 3600, "conclude": 600}

    assert (await start(api, "u4")).status_code == 409
    active = (await api.get("/api/teams/team_lead/meetings/active", headers=as_user("u5"))).json()
    assert active["id"] == state["id"]
    assert (await api.get("/api/teams/team_sales/meetings/active", headers=as_user("u6"))).json() is None


async def test_observer_cannot_start(api):
    assert (await start(api, "u5")).status_code == 403


async def test_join_is_open_to_readers_and_idempotent(api):
    meeting_id = (await start(api)).json()["id"]
    await act(api, meeting_id, "join", "u5")  # observers may join
    state = (await act(api, meeting_id, "join", "u5")).json()
    assert sorted(a["id"] for a in state["attendees"]) == ["u3", "u5"]
    assert (await act(api, meeting_id, "join", "u6")).status_code == 403  # not on the team


async def test_only_facilitator_advances_and_overrun_does_not_advance(api, monkeypatch):
    meeting_id = (await start(api)).json()["id"]
    await act(api, meeting_id, "join", "u4")
    assert (await act(api, meeting_id, "advance", "u4", section="ids")).status_code == 403

    state = (await act(api, meeting_id, "advance", "u3", section="ids")).json()
    assert state["section"] == "ids"

    monkeypatch.setattr(clock, "base", clock.base + timedelta(minutes=61))
    state = (await api.get("/api/teams/team_lead/meetings/active", headers=as_user("u4"))).json()
    assert (state["section"], state["over_time"]) == ("ids", True)
    assert state["server_now"] > state["section_started_at"]


async def test_rating_rules(api):
    meeting_id = (await start(api)).json()["id"]
    for user in ["u4", "u5"]:
        await act(api, meeting_id, "join", user)
    rate = lambda user, rating: api.put(f"/api/meetings/{meeting_id}/rating", json={"rating": rating}, headers=as_user(user))  # noqa: E731

    assert (await rate("u3", 8)).status_code == 409  # not in Conclude yet
    await act(api, meeting_id, "advance", "u3", section="conclude")
    assert (await rate("u5", 8)).status_code == 403  # observer
    assert (await rate("u2", 8)).status_code == 403  # Team Member who didn't join
    assert (await rate("u3", 11)).status_code == 422

    assert (await rate("u3", 9)).status_code == 204
    assert (await rate("u4", 8)).status_code == 204
    assert (await rate("u3", 7)).status_code == 204  # changed
    state = (await api.get("/api/teams/team_lead/meetings/active", headers=as_user("u3"))).json()
    assert state["ratings"] == [{"user_id": "u3", "rating": 7}, {"user_id": "u4", "rating": 8}]


async def test_end_stores_summary_matching_the_report(api, conn):
    meeting_id = (await start(api)).json()["id"]
    await act(api, meeting_id, "join", "u4")
    await api.post("/api/issues/i1/solve", json={"note": "fixed"}, headers=as_user("u3"))
    todo_id = (await api.post("/api/issues/i2/todos", json={"title": "Call them", "owner_id": "u4"},
                              headers=as_user("u3"))).json()["id"]
    await act(api, meeting_id, "advance", "u3", section="conclude")
    await api.put(f"/api/meetings/{meeting_id}/rating", json={"rating": 8}, headers=as_user("u3"))
    await api.put(f"/api/meetings/{meeting_id}/rating", json={"rating": 9}, headers=as_user("u4"))

    state = (await api.get("/api/teams/team_lead/meetings/active", headers=as_user("u3"))).json()
    assert [t["id"] for t in state["new_todos"]] == [todo_id]

    assert (await api.get(f"/api/meetings/{meeting_id}/summary", headers=as_user("u3"))).status_code == 409
    assert (await act(api, meeting_id, "end", "u4")).status_code == 403
    res = await act(api, meeting_id, "end", "u3")
    assert res.status_code == 200
    summary = res.json()
    assert (summary["issues_solved"], summary["todos_created"]) == (["i1"], [todo_id])
    assert (summary["attendee_ids"], summary["rating"], summary["scorecard_week"]) == (["u3", "u4"], 8.5, "2026-11-02")
    report = await build_report(conn, clock.now())
    assert summary == report["teams"]["team_lead"]["meetings"][meeting_id]

    assert (await api.get(f"/api/meetings/{meeting_id}/summary", headers=as_user("u5"))).json() == summary
    assert (await api.get("/api/teams/team_lead/meetings/active", headers=as_user("u3"))).json() is None
    assert (await act(api, meeting_id, "end", "u3")).status_code == 409
    assert (await act(api, meeting_id, "advance", "u3", section="ids")).status_code == 409
    assert (await api.put(f"/api/meetings/{meeting_id}/rating", json={"rating": 5}, headers=as_user("u3"))).status_code == 409


async def test_stored_summary_ignores_later_edits(api):
    meeting_id = (await start(api)).json()["id"]
    before = (await act(api, meeting_id, "end", "u3")).json()
    assert before["measurable_status"]["m1"] == "off_track"
    await api.put("/api/teams/team_lead/measurables/m1/scores/2026-11-02", json={"value": 99}, headers=as_user("u3"))
    assert (await api.get(f"/api/meetings/{meeting_id}/summary", headers=as_user("u3"))).json() == before


async def test_unknown_meeting_is_404(api):
    assert (await act(api, "nope", "join", "u3")).status_code == 404


async def test_seeded_meetings_have_stored_summaries_matching_the_report(api, conn):
    report = await build_report(conn, clock.now())
    for meeting_id in ["mt1", "mt2"]:
        res = await api.get(f"/api/meetings/{meeting_id}/summary", headers=as_user("u3"))
        assert res.json() == report["teams"]["team_lead"]["meetings"][meeting_id]
    missing = await conn.fetchval("SELECT count(*) FROM meetings WHERE ended_at IS NOT NULL AND summary IS NULL")
    assert missing == 0


async def test_timer_speed_keeps_the_reading_and_resets_on_a_new_section(api, monkeypatch):
    meeting_id = (await start(api)).json()["id"]
    await act(api, meeting_id, "join", "u4")
    assert (await act(api, meeting_id, "speed", "u4", speed=60)).status_code == 403  # facilitator only
    assert (await act(api, meeting_id, "speed", "u3", speed=7)).status_code == 422  # not an allowed speed

    monkeypatch.setattr(clock, "base", clock.base + timedelta(seconds=30))
    state = (await act(api, meeting_id, "speed", "u3", speed=60)).json()
    assert (state["timer_speed"], state["timer_anchor_seconds"]) == (60, 30)  # 30 real seconds so far, no jump

    monkeypatch.setattr(clock, "base", clock.base + timedelta(minutes=5))  # 5 real minutes at 60x = 5 hours
    state = (await api.get("/api/teams/team_lead/meetings/active", headers=as_user("u4"))).json()
    assert state["over_time"] is True  # the Scorecard's 5-minute box is long gone

    state = (await act(api, meeting_id, "speed", "u3", speed=1)).json()
    assert state["timer_anchor_seconds"] == 30 + 5 * 60 * 60  # back to 1x continues from the same reading

    state = (await act(api, meeting_id, "advance", "u3", section="ids")).json()
    assert (state["timer_speed"], state["timer_anchor_seconds"], state["over_time"]) == (1, 0, False)


async def test_list_ended_meetings_newest_first_and_team_scoped(api, conn):
    res = await api.get("/api/teams/team_lead/meetings", headers=as_user("u5"))
    assert res.status_code == 200
    ids = [m["id"] for m in res.json()]
    assert sorted(ids) == ["mt1", "mt2"]
    ended = [m["ended_at"] for m in res.json()]
    assert ended == sorted(ended, reverse=True)
    assert (await api.get("/api/teams/team_lead/meetings", headers=as_user("u6"))).status_code == 403
