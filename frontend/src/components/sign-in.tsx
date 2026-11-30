"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { apiSend } from "@/lib/api";
import { setUserId } from "@/lib/session";
import type { Member } from "@/lib/types";

const FIELD = "w-full rounded-md border bg-background px-3 py-2 text-sm";

/** Email + password. The server answers with an HttpOnly session cookie; we keep only the user id (for UI state). */
export function SignIn() {
  const client = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  return (
    <main className="grid min-h-screen place-items-center p-6">
      <div className="w-full max-w-sm space-y-6">
        <div className="space-y-1 text-center">
          <p className="text-sm font-semibold text-muted-foreground">Ninety</p>
          <h1 className="text-2xl font-semibold">Sign in</h1>
        </div>
        <form
          className="space-y-4 rounded-xl border p-6 shadow-sm"
          onSubmit={async (e) => {
            e.preventDefault();
            setPending(true);
            setError(null);
            try {
              const { user } = await apiSend<{ user: Member }>(
                "POST",
                "/auth/login",
                { email, password },
              );
              setUserId(user.id);
              await client.invalidateQueries({ queryKey: [user.id, "/me"] });
            } catch (err) {
              setError(err instanceof Error ? err.message : "Couldn't sign in");
            } finally {
              setPending(false);
            }
          }}
        >
          <label className="block space-y-1 text-sm">
            <span>Email</span>
            <input
              type="email"
              required
              autoComplete="username"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className={FIELD}
            />
          </label>
          <label className="block space-y-1 text-sm">
            <span>Password</span>
            <input
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className={FIELD}
            />
          </label>
          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
          <Button type="submit" className="w-full" disabled={pending}>
            Sign in
          </Button>
        </form>
        <p className="text-center text-xs text-muted-foreground">
          Demo: any seeded user (e.g. avery@acme.test, an Admin) with the
          password <code>ninety</code>. Use a second browser or a private window
          to be a second user.
        </p>
      </div>
    </main>
  );
}
