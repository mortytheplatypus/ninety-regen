"""WS /ws/teams/{team_id}: one socket per open Team or Meeting page. Server -> client only."""
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

from app.services.meetings import active_state
from app.deps import check_team_access, get_current_user, origin_allowed
from app.core.realtime import sockets

router = APIRouter()


@router.websocket("/ws/teams/{team_id}")
async def team_socket(
    ws: WebSocket,
    team_id: str,
):
    # CORS doesn't apply to WebSockets, so check the page's origin here (cross-site WebSocket hijacking).
    if not origin_allowed(ws):
        await ws.close(code=4403)

        return

    async with ws.app.state.pool.acquire() as conn:
        try:
            # the browser sends the session cookie on the handshake (same site as the page)
            user = await get_current_user(ws, conn)

            await check_team_access(conn, user, team_id)
        except HTTPException as e:
            await ws.close(code=4000 + e.status_code)  # 4401 / 4403 / 4404, mirroring the REST status

            return

    await ws.accept()

    sockets[team_id].add(ws)  # before reading state, so no event between the two can be missed

    try:
        async with ws.app.state.pool.acquire() as conn:
            # Late join, refresh and reconnect all start here: the current meeting state.
            await ws.send_json({"type": "meeting", "state": await active_state(conn, team_id)})

        while True:
            await ws.receive_text()  # nothing to read; this just waits for the disconnect
    except WebSocketDisconnect:
        pass
    finally:
        sockets[team_id].discard(ws)
