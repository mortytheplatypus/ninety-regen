"use client";

import { useSyncExternalStore } from "react";

// The signed-in seeded user, kept in localStorage so each browser can be a different user.
const KEY = "ninety.userId";
const listeners = new Set<() => void>();

function subscribe(onChange: () => void) {
  listeners.add(onChange);
  window.addEventListener("storage", onChange); // another tab changed it
  return () => {
    listeners.delete(onChange);
    window.removeEventListener("storage", onChange);
  };
}

function read(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

export function setUserId(userId: string | null) {
  try {
    if (userId) localStorage.setItem(KEY, userId);
    else localStorage.removeItem(KEY);
  } catch {
    // storage blocked: the change is lost on reload
  }
  listeners.forEach((l) => l());
}

/** undefined while hydrating (not known yet), null when signed out. */
export function useUserId(): string | null | undefined {
  return useSyncExternalStore(subscribe, read, () => undefined);
}
