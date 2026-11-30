"use client";

import { LogOut } from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import { apiSend } from "@/lib/api";
import { useMe } from "@/lib/queries";
import { setUserId } from "@/lib/session";

export function AppHeader({ teamId }: { teamId?: string }) {
  const router = useRouter();
  const me = useMe();
  const client = useQueryClient();

  return (
    <header className="flex flex-wrap items-center gap-3 border-b px-4 py-3">
      <Link href="/" className="font-semibold">
        Ninety
      </Link>
      <select
        aria-label="Team"
        value={teamId ?? ""}
        onChange={(e) => router.push(`/teams/${e.target.value}`)}
        className="h-8 rounded-lg border border-input bg-background px-2 text-sm"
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
    </header>
  );
}
