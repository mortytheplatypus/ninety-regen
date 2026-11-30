"""Team WebSocket: every attendee's screen follows the facilitator. Runs the real app on the test DB."""
import pytest
from starlette.websockets import WebSocketDisconnect

from tests.api.test_reads import as_user


def socket(client, user):
    return client.websocket_connect("/ws/teams/team_lead", headers=as_user(user))


def test_two_sockets_follow_the_facilitator(live_client):
    with socket(live_client, "u3") as facilitator, socket(live_client, "u5") as observer:
        for ws in (facilitator, observer):
            assert ws.receive_json() == {"type": "meeting", "state": None}

        meeting_id = live_client.post("/api/teams/team_lead/meetings", headers=as_user("u3")).json()["id"]
        for ws in (facilitator, observer):
            event = ws.receive_json()
            assert (event["type"], event["state"]["id"], event["state"]["section"]) == ("meeting", meeting_id, "scorecard")

        live_client.post(f"/api/meetings/{meeting_id}/advance", json={"section": "ids"}, headers=as_user("u3"))
        for ws in (facilitator, observer):
            assert ws.receive_json()["state"]["section"] == "ids"

        live_client.post(f"/api/meetings/{meeting_id}/speed", json={"speed": 60}, headers=as_user("u3"))
        for ws in (facilitator, observer):
            assert ws.receive_json()["state"]["timer_speed"] == 60

        live_client.post("/api/issues/i1/solve", json={"note": "done"}, headers=as_user("u3"))
        for ws in (facilitator, observer):
            assert ws.receive_json() == {"type": "changed", "resources": ["issues", "scorecard"]}

        live_client.post(f"/api/meetings/{meeting_id}/end", headers=as_user("u3"))
        for ws in (facilitator, observer):
            assert ws.receive_json() == {"type": "meeting", "state": None, "ended_meeting_id": meeting_id}


def test_reconnect_gets_current_state(live_client):
    meeting_id = live_client.post("/api/teams/team_lead/meetings", headers=as_user("u3")).json()["id"]
    live_client.post(f"/api/meetings/{meeting_id}/advance", json={"section": "conclude"}, headers=as_user("u3"))
    with socket(live_client, "u4") as late:
        state = late.receive_json()["state"]
        assert (state["id"], state["section"], state["facilitator_id"]) == (meeting_id, "conclude", "u3")


@pytest.mark.parametrize("user, code", [("u6", 4403), ("nobody", 4401)])
def test_socket_refuses_outsiders(live_client, user, code):
    with pytest.raises(WebSocketDisconnect) as refused:
        with socket(live_client, user) as ws:
            ws.receive_json()
    assert refused.value.code == code
