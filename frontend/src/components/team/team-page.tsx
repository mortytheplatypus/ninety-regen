"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect } from "react";

import { AppHeader } from "@/components/app-header";
import { useMe } from "@/lib/queries";
import { useUserId } from "@/lib/session";

import { IssuesSection } from "./issues-section";
import { RocksSection } from "./rocks-section";
import { ScorecardSection } from "./scorecard-section";
import { TodosSection } from "./todos-section";

export function TeamPage() {
  const { teamId } = useParams<{ teamId: string }>();
  const userId = useUserId();
  const me = useMe();
  const router = useRouter();

  useEffect(() => {
    if (userId === null || me.isError) router.replace("/");
  }, [userId, me.isError, router]);

  if (!userId || !me.data) return null;
  // UX only: the server refuses this team's data anyway (403).
  const team = me.data.teams.find((t) => t.id === teamId);
  // UX only: the server refuses observer writes anyway (403).
  const canEdit = me.data.role !== "observer";

  return (
    <>
      <AppHeader teamId={team?.id} />
      <main className="mx-auto w-full max-w-7xl space-y-6 p-4 md:p-6">
        {team ? (
          <>
            <h1 className="text-xl font-semibold">{team.name}</h1>
            <ScorecardSection teamId={team.id} canEdit={canEdit} />
            <IssuesSection teamId={team.id} canEdit={canEdit} />
            <TodosSection teamId={team.id} canEdit={canEdit} />
            <RocksSection teamId={team.id} />
          </>
        ) : (
          <p className="text-destructive">You don&apos;t have access to this team. Pick one of your teams above.</p>
        )}
      </main>
    </>
  );
}
