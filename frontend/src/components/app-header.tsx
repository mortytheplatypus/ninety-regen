"use client";

import { LogOut } from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { teamSlug } from "@/lib/format";
import { Button } from "@/components/ui/button";
import { apiSend } from "@/lib/api";
import { useMe } from "@/lib/queries";
import { setUserId } from "@/lib/session";

export function AppHeader({ teamId }: { teamId?: string }) {
  const router = useRouter();
  const me = useMe();
  const client = useQueryClient();

  return (
    <header className="sticky top-0 z-20 border-b bg-background/90 backdrop-blur">
      {/* Same width and gutters as <main> in TeamShell so header and content share edges. */}
      <div className="mx-auto flex w-full max-w-7xl flex-wrap items-center gap-3 px-4 py-3 md:px-6">
        <Link href="/" className="flex items-center gap-2 font-bold tracking-tight">
          <span
            aria-hidden
            className="grid size-6 place-items-center rounded-md bg-primary text-xs text-primary-foreground"
          >
            N
          </span>
          Ninety
        </Link>
        <span aria-hidden className="-mx-1 text-muted-foreground">
          /
        </span>
        <select
          aria-label="Team"
          value={teamId ?? ""}
          onChange={(e) => router.push(`/teams/${teamSlug(e.target.value)}`)}
          className="-ml-1 h-8 cursor-pointer rounded-md bg-transparent px-1 text-sm font-medium hover:bg-muted"
        >
          {!teamId && <option value="">Pick a team</option>}
          {me.data?.teams.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name}
            </option>
          ))}
        </select>
        <div className="ml-auto flex items-center gap-3">
          {me.data && (
            // Hover feedback only: there is no profile page to open yet.
            <div className="cursor-pointer rounded-md px-2 py-1 leading-tight transition-colors hover:bg-muted">
              <p className="text-sm font-bold">{me.data.name}</p>
              <p className="text-xs text-muted-foreground capitalize">
                {me.data.role.replace("_", " ")}
              </p>
            </div>
          )}
          <Button
            variant="ghost"
            size="icon"
            className="text-destructive hover:bg-destructive/10 hover:text-destructive"
            title="Sign out"
            aria-label="Sign out"
            onClick={async () => {
              await apiSend("POST", "/auth/logout").catch(() => {}); // signed out locally even if the server is down
              setUserId(null);
              client.clear(); // drop the previous user's cached data
              router.push("/");
            }}
          >
            <LogOut />
          </Button>
        </div>
      </div>
    </header>
  );
}
