"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiSend } from "@/lib/api";
import { useUserId } from "@/lib/session";
import type { Issue, Me, Member, Rock, Scorecard, TodoList } from "@/lib/types";

export function useUsers() {
  return useQuery({ queryKey: ["users"], queryFn: () => apiGet<Member[]>("/users", null) });
}

// Keyed by user, so switching user never shows the previous user's cached data.
export function useMe() {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/me"],
    queryFn: () => apiGet<Me>("/me", userId ?? null),
    enabled: Boolean(userId),
    retry: false,
  });
}

export function useScorecard(teamId: string) {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/scorecard", teamId],
    queryFn: () => apiGet<Scorecard>(`/teams/${teamId}/scorecard`, userId ?? null),
    enabled: Boolean(userId),
  });
}

/** Sets a week's score, or clears it when value is null. Refetches the Scorecard either way. */
export function useSaveScore(teamId: string) {
  const userId = useUserId();
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ measurableId, week, value }: { measurableId: string; week: string; value: number | null }) => {
      const path = `/teams/${teamId}/measurables/${measurableId}/scores/${week}`;
      return value === null ? apiSend("DELETE", path, userId ?? null) : apiSend("PUT", path, userId ?? null, { value });
    },
    onSettled: () => client.invalidateQueries({ queryKey: [userId, "/scorecard", teamId] }),
  });
}

export function useIssues(teamId: string, state: "open" | "solved") {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/issues", teamId, state],
    queryFn: () => apiGet<Issue[]>(`/teams/${teamId}/issues?state=${state}`, userId ?? null),
    enabled: Boolean(userId),
  });
}

export function useTodos(teamId: string) {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/todos", teamId],
    queryFn: () => apiGet<TodoList>(`/teams/${teamId}/todos`, userId ?? null),
    enabled: Boolean(userId),
  });
}

export function useRocks(teamId: string) {
  const userId = useUserId();
  return useQuery({
    queryKey: [userId, "/rocks", teamId],
    queryFn: () => apiGet<Rock[]>(`/teams/${teamId}/rocks`, userId ?? null),
    enabled: Boolean(userId),
  });
}
