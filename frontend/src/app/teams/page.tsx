"use client";

import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight, LogOut } from "lucide-react";
import Link from "next/link";

import { SignIn } from "@/components/sign-in";
import { Button } from "@/components/ui/button";
import { apiSend } from "@/lib/api";
import { teamSlug } from "@/lib/format";
import { useMe } from "@/lib/queries";
import { setUserId, useUserId } from "@/lib/session";

// Same soft tints the team page sections use, cycled so each team gets its own colour.
const TILES = [
  "bg-rose-50 text-rose-900 ring-rose-200",
  "bg-violet-50 text-violet-900 ring-violet-200",
  "bg-amber-50 text-amber-900 ring-amber-200",
  "bg-sky-50 text-sky-900 ring-sky-200",
  "bg-emerald-50 text-emerald-900 ring-emerald-200",
];

const initials = (name: string) =>
  name
    .split(" ")
    .map((w) => w[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

/** /teams: pick a team (left), see who you're signed in as (right). No app header on purpose. */
export default function TeamsPage() {
  const userId = useUserId();
  const me = useMe();
  const client = useQueryClient();

  if (userId === undefined) return null; // hydrating
  if (!userId || me.isError) return <SignIn />;
  if (!me.data) return null; // loading

  const { name, email, role, teams } = me.data;

  return (
    <div className="min-h-screen bg-[radial-gradient(ellipse_at_top_left,var(--muted),transparent_55%)]">
      <main className="mx-auto flex min-h-screen w-full max-w-4xl flex-col justify-center gap-6 p-6">
        <header className="space-y-3">
          <div className="flex items-center gap-2 font-bold tracking-tight">
            <span
              aria-hidden
              className="grid size-7 place-items-center rounded-md bg-primary text-xs text-primary-foreground"
            >
              N
            </span>
            Ninety
          </div>
          <div className="space-y-1">
            <p className="text-sm text-muted-foreground">
              Open a team&apos;s scorecard, rocks, to-dos and issues.
            </p>
          </div>
        </header>

        <div className="grid items-stretch gap-6 md:grid-cols-[1fr_19rem]">
          <section className="rounded-2xl border bg-background p-3 shadow-sm">
            {teams.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                You aren&apos;t on any team yet.
              </p>
            ) : (
              <ul className="space-y-2">
                {teams.map((t, i) => (
                  <li key={t.id}>
                    <Link
                      href={`/teams/${teamSlug(t.id)}`}
                      className="group flex items-center gap-4 rounded-xl border bg-background p-3 transition-all hover:-translate-y-0.5 hover:shadow-md focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none"
                    >
                      <span
                        aria-hidden
                        className={`grid size-11 place-items-center rounded-xl text-base font-semibold ring-1 ${TILES[i % TILES.length]}`}
                      >
                        {t.name[0]}
                      </span>
                      <span className="flex-1 text-base font-medium">
                        {t.name}
                      </span>
                      <ArrowRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-1 group-hover:text-foreground" />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <aside className="flex flex-col gap-5 rounded-2xl border bg-background p-5 shadow-sm">
            <div className="flex items-center gap-3">
              <span
                aria-hidden
                className="grid size-12 shrink-0 place-items-center rounded-full bg-primary text-sm font-semibold text-primary-foreground"
              >
                {initials(name)}
              </span>
              <div className="min-w-0">
                <p className="text-xs text-muted-foreground">
                  You are logged in as
                </p>
                <p className="truncate text-base font-semibold">{name}</p>
              </div>
            </div>
            <dl className="space-y-2 border-t pt-4 text-sm">
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground">Email</dt>
                <dd className="truncate font-medium">{email}</dd>
              </div>
              <div className="flex items-center justify-between gap-3">
                <dt className="text-muted-foreground">Role</dt>
                <dd className="rounded-full bg-muted px-2.5 py-0.5 text-xs font-medium capitalize">
                  {role.replace("_", " ")}
                </dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground">Teams</dt>
                <dd className="font-medium">{teams.length}</dd>
              </div>
            </dl>
            <Button
              variant="destructive"
              className="mt-auto w-full"
              onClick={async () => {
                await apiSend("POST", "/auth/logout").catch(() => {}); // signed out locally even if the server is down
                setUserId(null);
                client.clear(); // drop the previous user's cached data
              }}
            >
              <LogOut /> Sign out
            </Button>
          </aside>
        </div>
      </main>
    </div>
  );
}
