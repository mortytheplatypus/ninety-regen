"use client";

import { CircleAlert, ListChecks, Mountain, Play } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { AppHeader } from "@/components/app-header";
import { Button } from "@/components/ui/button";
import { SECTION_LABEL, teamIdFromSlug, teamSlug } from "@/lib/format";
import { useActiveMeeting, useMe, useMeetingWrite } from "@/lib/queries";
import { useTeamSocket } from "@/lib/realtime";
import { useUserId } from "@/lib/session";
import type { Me, TeamRef } from "@/lib/types";

import { IssuesSection } from "./issues-section";
import { RocksSection } from "./rocks-section";
import { ScorecardSection } from "./scorecard-section";
import { TONES } from "./section-card";
import { TodosSection } from "./todos-section";

type ShellContext = { team: TeamRef; me: Me; canEdit: boolean };

/** Signed-in, team-scoped page frame shared by the Team and Meeting pages. */
export function TeamShell({
  children,
}: {
  children: (ctx: ShellContext) => React.ReactNode;
}) {
  const { teamId } = useParams<{ teamId: string }>();
  const userId = useUserId();
  const me = useMe();
  const router = useRouter();

  useEffect(() => {
    if (userId === null || me.isError) router.replace("/");
  }, [userId, me.isError, router]);

  if (!userId || !me.data) return null;
  // UX only: the server refuses this team's data anyway (403).
  const team = me.data.teams.find((t) => t.id === teamIdFromSlug(teamId));
  // UX only: the server refuses observer writes anyway (403).
  const canEdit = me.data.role !== "observer";

  return (
    <>
      <AppHeader teamId={team?.id} />
      <main className="mx-auto w-full max-w-7xl space-y-6 p-4 md:p-6">
        {team ? (
          children({ team, me: me.data, canEdit })
        ) : (
          <p className="text-destructive">
            You don&apos;t have access to this team. Pick one of your teams
            above.
          </p>
        )}
      </main>
    </>
  );
}

export function TeamPage() {
  return (
    <TeamShell>
      {({ team, canEdit }) => <TeamContent team={team} canEdit={canEdit} />}
    </TeamShell>
  );
}

function TeamContent({ team, canEdit }: { team: TeamRef; canEdit: boolean }) {
  useTeamSocket(team.id); // live: other people's changes refetch the sections below
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("issues");
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">{team.name}</h1>
        <MeetingBanner teamId={team.id} canEdit={canEdit} />
      </div>
      <ScorecardSection teamId={team.id} canEdit={canEdit} />
      <div
        role="tablist"
        aria-label="Team sections"
        className="flex gap-1 border-b"
      >
        {TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls={`panel-${t.id}`}
            onClick={() => setTab(t.id)}
            className={`-mb-px flex items-center gap-1.5 rounded-t-md border-b-2 px-4 py-2 text-sm font-medium ${
              tab === t.id
                ? `${TONES[t.id].edge} ${TONES[t.id].band} ${TONES[t.id].text}`
                : "border-transparent text-muted-foreground hover:text-foreground"
            }`}
          >
            <t.icon className="size-4" /> {t.label}
          </button>
        ))}
      </div>
      <div className="min-h-[28rem]">
        {TABS.map((t) => (
          <div
            key={t.id}
            role="tabpanel"
            id={`panel-${t.id}`}
            aria-labelledby={`tab-${t.id}`}
            hidden={tab !== t.id}
          >
            {t.id === "issues" && (
              <IssuesSection teamId={team.id} canEdit={canEdit} />
            )}
            {t.id === "todos" && (
              <TodosSection teamId={team.id} canEdit={canEdit} />
            )}
            {t.id === "rocks" && (
              <RocksSection teamId={team.id} canEdit={canEdit} />
            )}
          </div>
        ))}
      </div>
    </>
  );
}

const TABS = [
  { id: "issues", label: "Issues", icon: CircleAlert },
  { id: "todos", label: "To-Dos", icon: ListChecks },
  { id: "rocks", label: "Rocks", icon: Mountain },
] as const;

function MeetingBanner({
  teamId,
  canEdit,
}: {
  teamId: string;
  canEdit: boolean;
}) {
  const meeting = useActiveMeeting(teamId);
  const write = useMeetingWrite(teamId);
  const router = useRouter();
  const meetingPath = `/teams/${teamSlug(teamId)}/meeting`;

  if (meeting.data) {
    return (
      <p
        role="status"
        className="flex items-center gap-2 rounded-md bg-emerald-50 px-2 py-0.5 text-sm text-emerald-800"
      >
        Level 10 Meeting in progress · {SECTION_LABEL[meeting.data.section]}
        <Link
          href={meetingPath}
          className="font-medium underline underline-offset-2"
        >
          Join
        </Link>
      </p>
    );
  }
  if (meeting.isPending) return null;
  return (
    <div className="flex flex-wrap items-center gap-3">
      {canEdit && (
        <Button
          size="sm"
          disabled={write.isPending}
          onClick={() =>
            write.mutate(
              { kind: "start" },
              { onSuccess: () => router.push(meetingPath) },
            )
          }
        >
          <Play /> Start Level 10 Meeting
        </Button>
      )}
      {/* With no meeting running, the meeting page lists the past ones. */}
      <Link
        href={meetingPath}
        className="text-sm font-medium underline underline-offset-2"
      >
        Past meetings
      </Link>
      {write.isError && (
        <p role="alert" className="text-sm text-destructive">
          Couldn&apos;t start the meeting: {write.error.message}
        </p>
      )}
    </div>
  );
}
