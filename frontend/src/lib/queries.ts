"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiSend } from "@/lib/api";
import { useUserId } from "@/lib/session";
import type {
  Issue,
  MeetingState,
  EndedMeeting,
  MeetingSummary,
  Me,
  Member,
  Rock,
  Scorecard,
  Section,
  TodoList,
} from "@/lib/types";

export function useUsers() {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/users"],
    queryFn: () => apiGet<Member[]>("/users"),
    enabled: Boolean(userId),
  });
}

// Keyed by user, so switching user never shows the previous user's cached data.
export function useMe() {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/me"],
    queryFn: () => apiGet<Me>("/me"),
    enabled: Boolean(userId),
    retry: false,
  });
}

export function useScorecard(teamId: string) {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/scorecard", teamId],
    queryFn: () => apiGet<Scorecard>(`/teams/${teamId}/scorecard`),
    enabled: Boolean(userId),
  });
}

/** Sets a week's score, or clears it when value is null. Refetches the Scorecard either way. */
export function useSaveScore(teamId: string) {
  const userId = useUserId();
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({
      measurableId,
      week,
      value,
    }: {
      measurableId: string;
      week: string;
      value: number | null;
    }) => {
      const path = `/teams/${teamId}/measurables/${measurableId}/scores/${week}`;
      return value === null
        ? apiSend("DELETE", path)
        : apiSend("PUT", path, { value });
    },
    onSettled: () =>
      client.invalidateQueries({ queryKey: [userId, "/scorecard", teamId] }),
  });
}

export type IssueAction =
  | { kind: "create"; title: string; priority: number | null }
  | { kind: "priority"; issueId: string; priority: number | null }
  | { kind: "solve"; issueId: string; note: string }
  | { kind: "fromRock"; rockId: string; title?: string }
  | { kind: "fromTodo"; todoId: string; title?: string }
  | { kind: "fromCell"; measurableId: string; week: string; title?: string }; // title: omit for the server's default

/** Create an Issue (directly or from an off-track Scorecard cell), set its priority, or solve it. Refetches Issues and the Scorecard (its open-Issue links). */
export function useIssueWrite(teamId: string) {
  const userId = useUserId() ?? null;
  const client = useQueryClient();
  return useMutation({
    mutationFn: (action: IssueAction) => {
      switch (action.kind) {
        case "create":
          return apiSend("POST", `/teams/${teamId}/issues`, {
            title: action.title,
            priority: action.priority,
          });
        case "priority":
          return apiSend("PATCH", `/issues/${action.issueId}`, {
            priority: action.priority,
          });
        case "solve":
          return apiSend("POST", `/issues/${action.issueId}/solve`, {
            note: action.note,
          });
        case "fromRock": // an off-track Rock can have several smaller Issues
          return apiSend(
            "POST",
            `/teams/${teamId}/rocks/${action.rockId}/issues`,
            action.title ? { title: action.title } : undefined,
          );
        case "fromTodo": // a To-Do that isn't done
          return apiSend(
            "POST",
            `/todos/${action.todoId}/issues`,
            action.title ? { title: action.title } : undefined,
          );
        case "fromCell": // Make it an Issue: the server returns the cell's unsolved Issue if it already has one
          return apiSend(
            "POST",
            `/teams/${teamId}/measurables/${action.measurableId}/weeks/${action.week}/issue`,
            action.title ? { title: action.title } : undefined,
          );
      }
    },
    onSettled: () =>
      Promise.all([
        client.invalidateQueries({ queryKey: [userId, "/issues", teamId] }),
        client.invalidateQueries({ queryKey: [userId, "/scorecard", teamId] }),
      ]),
  });
}

export function useIssues(teamId: string, state: "open" | "solved") {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/issues", teamId, state],
    queryFn: () => apiGet<Issue[]>(`/teams/${teamId}/issues?state=${state}`),
    enabled: Boolean(userId),
  });
}

export function useTodos(teamId: string) {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/todos", teamId],
    queryFn: () => apiGet<TodoList>(`/teams/${teamId}/todos`),
    enabled: Boolean(userId),
  });
}

export function useRocks(teamId: string) {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/rocks", teamId],
    queryFn: () => apiGet<Rock[]>(`/teams/${teamId}/rocks`),
    enabled: Boolean(userId),
  });
}

export function useMembers(teamId: string) {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/members", teamId],
    queryFn: () => apiGet<Member[]>(`/teams/${teamId}/members`),
    enabled: Boolean(userId),
  });
}

export type TodoAction =
  | { kind: "create"; issueId: string; title: string; ownerId: string }
  | { kind: "done"; todoId: string; done: boolean };

/** Add a To-Do to an Issue, or mark one done / not done. Refetches To-Dos. */
export function useTodoWrite(teamId: string) {
  const userId = useUserId() ?? null;
  const client = useQueryClient();
  return useMutation({
    mutationFn: (action: TodoAction) => {
      if (action.kind === "create") {
        return apiSend("POST", `/issues/${action.issueId}/todos`, {
          title: action.title,
          owner_id: action.ownerId,
        });
      }
      return apiSend(
        action.done ? "POST" : "DELETE",
        `/todos/${action.todoId}/done`,
      );
    },
    onSettled: () =>
      client.invalidateQueries({ queryKey: [userId, "/todos", teamId] }),
  });
}

/** The team's active meeting, or null. Kept live by useTeamSocket, which writes into this same query. */
export function useActiveMeeting(teamId: string) {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/meeting", teamId],
    queryFn: () =>
      apiGet<MeetingState | null>(`/teams/${teamId}/meetings/active`),
    enabled: Boolean(userId),
  });
}

export type MeetingAction =
  | { kind: "start" }
  | { kind: "join"; meetingId: string }
  | { kind: "advance"; meetingId: string; section: Section }
  | { kind: "speed"; meetingId: string; speed: number }
  | { kind: "end"; meetingId: string }
  | { kind: "rate"; meetingId: string; rating: number };

/** Start, join, advance, rate or end the team's meeting. A returned state (or null after end) goes straight into
 * the meeting query, so the caller's screen doesn't wait for its own socket event. */
export function useMeetingWrite(teamId: string) {
  const userId = useUserId() ?? null;
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (
      action: MeetingAction,
    ): Promise<MeetingState | null | undefined> => {
      switch (action.kind) {
        case "start":
          return apiSend<MeetingState>("POST", `/teams/${teamId}/meetings`);
        case "join":
          return apiSend<MeetingState>(
            "POST",
            `/meetings/${action.meetingId}/join`,
          );
        case "advance":
          return apiSend<MeetingState>(
            "POST",
            `/meetings/${action.meetingId}/advance`,
            { section: action.section },
          );
        case "speed":
          return apiSend<MeetingState>(
            "POST",
            `/meetings/${action.meetingId}/speed`,
            { speed: action.speed },
          );
        case "end":
          await apiSend("POST", `/meetings/${action.meetingId}/end`);
          return null;
        case "rate": // 204; the new ratings arrive over the socket
          await apiSend("PUT", `/meetings/${action.meetingId}/rating`, {
            rating: action.rating,
          });
          return undefined;
      }
    },
    onSuccess: (state, action) => {
      if (state !== undefined)
        client.setQueryData([userId, "/meeting", teamId], state);
      // the ended meeting joins the Past meetings list
      if (action.kind === "end")
        client.invalidateQueries({ queryKey: [userId, "/meetings", teamId] });
    },
  });
}

export function useEndedMeetings(teamId: string) {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/meetings", teamId],
    queryFn: () => apiGet<EndedMeeting[]>(`/teams/${teamId}/meetings`),
    enabled: Boolean(userId),
  });
}

export function useMeetingSummary(meetingId: string) {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/summary", meetingId],
    queryFn: () => apiGet<MeetingSummary>(`/meetings/${meetingId}/summary`),
    enabled: Boolean(userId),
  });
}
