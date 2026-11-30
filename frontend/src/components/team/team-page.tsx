"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect } from "react";

import { AppHeader } from "@/components/app-header";
import { SECTION_LABEL } from "@/lib/format";
import { useActiveMeeting, useMe } from "@/lib/queries";
import { useTeamSocket } from "@/lib/realtime";
import { useUserId } from "@/lib/session";
import type { TeamRef } from "@/lib/types";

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
          <TeamContent team={team} canEdit={canEdit} />
        ) : (
          <p className="text-destructive">You don&apos;t have access to this team. Pick one of your teams above.</p>
        )}
      </main>
    </>
  );
}

function TeamContent({ team, canEdit }: { team: TeamRef; canEdit: boolean }) {
  useTeamSocket(team.id); // live: other people's changes refetch the sections below
  const meeting = useActiveMeeting(team.id);
  return (
    <>
      <div className="flex flex-wrap items-baseline gap-3">
        <h1 className="text-xl font-semibold">{team.name}</h1>
        {meeting.data && (
          <p role="status" className="rounded-md bg-emerald-50 px-2 py-0.5 text-sm text-emerald-800">
            Level 10 Meeting in progress · {SECTION_LABEL[meeting.data.section]}
          </p>
        )}
      </div>
      <ScorecardSection teamId={team.id} canEdit={canEdit} />
      <IssuesSection teamId={team.id} canEdit={canEdit} />
      <TodosSection teamId={team.id} canEdit={canEdit} />
      <RocksSection teamId={team.id} />
    </>
  );
}
