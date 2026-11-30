"use client";

import { useQuery } from "@tanstack/react-query";

import { apiGet } from "@/lib/api";
import { useUserId } from "@/lib/session";
import type { Me, Member } from "@/lib/types";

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
