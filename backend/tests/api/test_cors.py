"""Only the web app's origin (CORS_ORIGINS, default http://localhost:3000) may use the session cookie from a browser."""
import pytest
from starlette.websockets import WebSocketDisconnect

from tests.api.test_reads import as_user

APP = "http://localhost:3000"
EVIL = "http://localhost:5000"  # same site as the API (cookie is sent), different origin


@pytest.mark.parametrize("origin, allowed", [(APP, True), (EVIL, False)])
async def test_preflight(api, origin, allowed):
    res = await api.options("/api/issues/i1/solve", headers={
        "Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
    assert (res.headers.get("access-control-allow-origin") == origin) is allowed
    if allowed:
        assert res.headers["access-control-allow-credentials"] == "true"


async def test_foreign_origin_cannot_write(api):
    res = await api.post("/api/todos/t12/done", headers={**as_user("u3"), "Origin": EVIL})
    assert (res.status_code, res.json()) == (403, {"detail": "origin not allowed"})


async def test_foreign_origin_gets_no_cors_read_access(api):
    # Reads aren't blocked server-side (CORS stops the page reading the answer); the browser gets no allow-origin.
    res = await api.get("/api/me", headers={**as_user("u3"), "Origin": EVIL})
    assert "access-control-allow-origin" not in res.headers


@pytest.mark.parametrize("origin", [APP, "http://test"])  # the web app, and the API's own origin (Swagger /docs)
async def test_allowed_origins_can_write(api, origin):
    assert (await api.post("/api/todos/t12/done", headers={**as_user("u3"), "Origin": origin})).status_code == 204


def test_websocket_from_foreign_origin_is_refused(live_client):
    with pytest.raises(WebSocketDisconnect) as refused:
        with live_client.websocket_connect("/ws/teams/team_lead", headers={**as_user("u3"), "Origin": EVIL}) as ws:
            ws.receive_json()
    assert refused.value.code == 4403

    with live_client.websocket_connect("/ws/teams/team_lead", headers={**as_user("u3"), "Origin": APP}) as ws:
        assert ws.receive_json()["type"] == "meeting"
