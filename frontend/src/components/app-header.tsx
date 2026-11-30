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
            // Hover (or keyboard focus) shows the profile card; there is no profile page to open yet.
            <div
              tabIndex={0}
              className="group relative cursor-pointer rounded-md px-2 py-1 leading-tight transition-colors outline-none hover:bg-muted focus-visible:bg-muted"
            >
              <p className="text-sm font-bold">{me.data.name}</p>
              <p className="text-xs text-muted-foreground capitalize">
                {me.data.role.replace("_", " ")}
              </p>
              <div
                role="tooltip"
                className="invisible absolute top-full right-0 z-30 mt-2 w-64 space-y-2 rounded-lg border bg-background p-3 text-left opacity-0 shadow-lg transition-opacity group-hover:visible group-hover:opacity-100 group-focus-visible:visible group-focus-visible:opacity-100"
              >
                <div>
                  <p className="text-sm font-bold">{me.data.name}</p>
                  <p className="text-xs text-muted-foreground">{me.data.email}</p>
                </div>
                <dl className="space-y-1 text-xs">
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted-foreground">Role</dt>
                    <dd className="font-medium capitalize">{me.data.role.replace("_", " ")}</dd>
                  </div>
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted-foreground">
                      {me.data.teams.length === 1 ? "Team" : "Teams"}
                    </dt>
                    <dd className="text-right font-medium">
                      {me.data.teams.map((t) => t.name).join(", ") || "None"}
                    </dd>
                  </div>
                </dl>
              </div>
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
