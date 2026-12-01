"""Per-team WebSocket fan-out. Events carry full state or "refetch these" hints, never deltas, so a client that
missed one recovers with the next event or by reconnecting (which resends the current meeting state)."""
from collections import defaultdict

from fastapi import WebSocket

# shortcut: in-process hub, so it only reaches sockets on this one uvicorn worker; for several workers or hosts,
# fan out through Postgres LISTEN/NOTIFY (or Redis pub/sub) instead.
sockets: dict[str, set[WebSocket]] = defaultdict(set)


async def publish(team_id: str, event: dict) -> None:
    for ws in list(sockets[team_id]):
        try:
            await ws.send_json(event)
        except Exception:  # closed mid-send: forget it; the client reconnects and gets fresh state
            sockets[team_id].discard(ws)


async def publish_changed(team_id: str, *resources: str) -> None:
    """Tell the team's screens which Team page sections to refetch."""

    await publish(team_id, {"type": "changed", "resources": list(resources)})
