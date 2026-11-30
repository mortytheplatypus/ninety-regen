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
    <header className="border-b">
      {/* Same width and gutters as <main> in TeamShell so header and content share edges. */}
      <div className="mx-auto flex w-full max-w-7xl flex-wrap items-center gap-3 px-4 py-3 md:px-6">
        <Link href="/" className="font-semibold">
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
        <div className="ml-auto flex items-center gap-2 text-sm">
          {me.data && <span>{me.data.name}</span>}
          <Button
            variant="ghost"
            size="sm"
            onClick={async () => {
              await apiSend("POST", "/auth/logout").catch(() => {}); // signed out locally even if the server is down
              setUserId(null);
              client.clear(); // drop the previous user's cached data
              router.push("/");
            }}
          >
            <LogOut /> Sign out
          </Button>
        </div>
      </div>
    </header>
  );
}
