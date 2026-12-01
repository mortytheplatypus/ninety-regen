"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";

import { API_URL } from "@/lib/api";
import { useUserId } from "@/lib/session";
import type { MeetingState } from "@/lib/types";

type TeamEvent =
  | { type: "changed"; resources: string[] }
  | { type: "meeting"; state: MeetingState | null; ended_meeting_id?: string };

/** Parses a socket frame; null when it isn't a known event, so one bad frame can't break the connection. */
function parseEvent(data: unknown): TeamEvent | null {
  try {
    const event = JSON.parse(String(data));
    if (event?.type === "meeting") return event;
    if (event?.type === "changed" && Array.isArray(event.resources)) return event;
  } catch {
    console.debug("Failed to parse socket frame:", data);
  }
  return null;
}

const REFUSED = [4401, 4403, 4404]; // the server said no: retrying won't help
const RETRY_MS = 1000;

/** One WebSocket per open team page. Server events update this team's queries; reconnects until unmounted. */
export function useTeamSocket(teamId: string) {
  const userId = useUserId();
  const client = useQueryClient();

  useEffect(() => {
    if (!userId) return;
    let ws: WebSocket;
    let retry: ReturnType<typeof setTimeout>;
    let stopped = false;
    let reconnecting = false;

    const connect = () => {
      // The browser sends the session cookie on the handshake; the server checks it like any request.
      ws = new WebSocket(`${API_URL.replace(/^http/, "ws")}/ws/teams/${teamId}`);
      ws.onopen = () => {
        // Events may have been missed while disconnected, so refetch everything for this team.
        if (reconnecting) client.invalidateQueries({ predicate: (q) => q.queryKey[0] === userId && q.queryKey[2] === teamId });
      };
      ws.onmessage = (msg) => {
        const event = parseEvent(msg.data);
        if (!event) return;
        if (event.type === "meeting") client.setQueryData([userId, "/meeting", teamId], event.state);
        // resource names match the query keys: "scorecard" -> [userId, "/scorecard", teamId, ...]
        else for (const resource of event.resources) client.invalidateQueries({ queryKey: [userId, `/${resource}`, teamId] });
      };
      ws.onclose = (e) => {
        if (stopped || REFUSED.includes(e.code)) return;
        reconnecting = true;
        retry = setTimeout(connect, RETRY_MS);
      };
    };

    connect();
    return () => {
      stopped = true;
      clearTimeout(retry);
      ws.close();
    };
  }, [teamId, userId, client]);
}
