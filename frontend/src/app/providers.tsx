"use client";

import {
  MutationCache,
  QueryCache,
  QueryClient,
  QueryClientProvider,
} from "@tanstack/react-query";
import { useState } from "react";

import { ApiError } from "@/lib/api";
import { setUserId } from "@/lib/session";

function makeClient(): QueryClient {
  // The session cookie expired or was revoked: forget the user so every page falls back to sign-in.
  const onError = (error: Error) => {
    if (error instanceof ApiError && error.status === 401) {
      setUserId(null);
      client.clear();
    }
  };
  const client = new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    defaultOptions: {
      queries: {
        staleTime: 30_000, // the team socket invalidates on change, so a short freshness window is safe
        // A 4xx is the server's answer (forbidden, not found, validation): repeating it can't help.
        retry: (count, error) =>
          !(error instanceof ApiError && error.status < 500) && count < 2,
      },
    },
  });
  return client;
}

export function Providers({ children }: { children: React.ReactNode }) {
  // One client per browser tab, created once (not per render).
  const [client] = useState(makeClient);
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
