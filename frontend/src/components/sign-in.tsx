"use client";

import Link from "next/link";

import { Button } from "@/components/ui/button";
import { useUsers } from "@/lib/queries";
import { setUserId } from "@/lib/session";
import type { Role } from "@/lib/types";

const ROLE_LABEL: Record<Role, string> = { admin: "Admin", team_member: "Team Member", observer: "Observer" };

/** Seeded user picker: the brief allows this instead of sign-up. */
export function SignIn() {
  const users = useUsers();
  return (
    <main className="mx-auto w-full max-w-md space-y-4 p-6">
      <h1 className="text-xl font-semibold">Sign in</h1>
      <p className="text-sm text-muted-foreground">Pick a seeded user. Each browser can be a different user.</p>
      {users.isPending && <p className="text-sm">Loading…</p>}
      {users.isError && <p className="text-sm text-destructive">Couldn&apos;t reach the server: {users.error.message}</p>}
      <ul className="space-y-1">
        {users.data?.map((u) => (
          <li key={u.id}>
            <Button variant="outline" className="w-full justify-between" onClick={() => setUserId(u.id)}>
              <span>{u.name}</span>
              <span className="text-xs text-muted-foreground">{ROLE_LABEL[u.role]}</span>
            </Button>
          </li>
        ))}
      </ul>
      <Link href="/db" className="block text-xs text-muted-foreground underline">
        View raw database tables
      </Link>
    </main>
  );
}
