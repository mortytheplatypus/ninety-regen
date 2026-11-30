"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";

import { API_URL } from "@/lib/api";
import { useUserId } from "@/lib/session";
import type { MeetingState } from "@/lib/types";

type TeamEvent =
  | { type: "changed"; resources: string[] }
  | { type: "meeting"; state: MeetingState | null; ended_meeting_id?: string };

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
      // shortcut: user id in the query string (browsers can't set WebSocket headers); use the session cookie with real login.
      ws = new WebSocket(`${API_URL.replace(/^http/, "ws")}/ws/teams/${teamId}?user_id=${encodeURIComponent(userId)}`);
      ws.onopen = () => {
        // Events may have been missed while disconnected, so refetch everything for this team.
        if (reconnecting) client.invalidateQueries({ predicate: (q) => q.queryKey[0] === userId && q.queryKey[2] === teamId });
      };
      ws.onmessage = (msg) => {
        const event = JSON.parse(msg.data) as TeamEvent;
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
