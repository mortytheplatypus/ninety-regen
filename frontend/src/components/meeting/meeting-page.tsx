"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { IssuesSection } from "@/components/team/issues-section";
import { ScorecardSection } from "@/components/team/scorecard-section";
import { TeamShell } from "@/components/team/team-page";
import { Button } from "@/components/ui/button";
import { SECTION_LABEL } from "@/lib/format";
import { useActiveMeeting, useMeetingWrite } from "@/lib/queries";
import { useTeamSocket } from "@/lib/realtime";
import type { Me, MeetingState, Section, TeamRef } from "@/lib/types";

const AGENDA: Section[] = ["scorecard", "ids", "conclude"];

export function MeetingPage() {
  return <TeamShell>{(ctx) => <Meeting {...ctx} />}</TeamShell>;
}

function Meeting({ team, me, canEdit }: { team: TeamRef; me: Me; canEdit: boolean }) {
  useTeamSocket(team.id); // section, timer, attendees and the sections' data all follow the server
  const meeting = useActiveMeeting(team.id);
  const write = useMeetingWrite(team.id);
  const { mutate } = write;
  const state = meeting.data;

  // Opening this page while a meeting runs means attending it (once per meeting).
  const joined = useRef<string | null>(null);
  useEffect(() => {
    if (state && joined.current !== state.id && !state.attendees.some((a) => a.id === me.id)) {
      joined.current = state.id;
      mutate({ kind: "join", meetingId: state.id });
    }
  }, [state, me.id, mutate]);

  const title = (
    <div className="flex flex-wrap items-baseline gap-3">
      <h1 className="text-xl font-semibold">{team.name} · Level 10 Meeting</h1>
      <Link href={`/teams/${team.id}`} className="text-sm underline underline-offset-2">
        Back to team page
      </Link>
    </div>
  );
  const error = write.isError && (
    <p role="alert" className="text-sm text-destructive">
      {write.error.message}
    </p>
  );

  if (meeting.isPending) return title;
  if (!state) {
    return (
      <>
        {title}
        <p className="text-sm text-muted-foreground">No meeting is running for this team.</p>
        {canEdit && (
          <Button size="sm" disabled={write.isPending} onClick={() => mutate({ kind: "start" })}>
            Start Level 10 Meeting
          </Button>
        )}
        {error}
      </>
    );
  }

  const isFacilitator = state.facilitator_id === me.id;
  return (
    <>
      {title}
      {error}
      <div className="grid gap-6 md:grid-cols-[16rem_1fr]">
        <aside className="space-y-6">
          <section aria-label="Agenda" className="space-y-2 rounded-lg border p-4">
            <h2 className="font-semibold">Agenda</h2>
            <ol className="space-y-2">
              {AGENDA.map((section) => {
                const current = section === state.section;
                return (
                  <li
                    key={section}
                    aria-current={current ? "step" : undefined}
                    className={`rounded-md px-2 py-1.5 text-sm ${current ? "bg-muted font-medium" : ""}`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span>
                        {SECTION_LABEL[section]} · {state.section_seconds[section] / 60} min
                      </span>
                      {isFacilitator && !current && (
                        <Button
                          size="xs"
                          variant="outline"
                          disabled={write.isPending}
                          onClick={() => mutate({ kind: "advance", meetingId: state.id, section })}
                        >
                          Go
                        </Button>
                      )}
                    </div>
                    {current && <SectionTimer state={state} receivedAt={meeting.dataUpdatedAt} />}
                  </li>
                );
              })}
            </ol>
            {isFacilitator && (
              <Button
                size="sm"
                variant="destructive"
                className="w-full"
                disabled={write.isPending}
                onClick={() => {
                  if (window.confirm("End the meeting for everyone?")) mutate({ kind: "end", meetingId: state.id });
                }}
              >
                End meeting
              </Button>
            )}
          </section>

          <section aria-label="Attendees" className="space-y-2 rounded-lg border p-4">
            <h2 className="font-semibold">Attendees ({state.attendees.length})</h2>
            <ul className="space-y-1 text-sm">
              {state.attendees.map((a) => (
                <li key={a.id}>
                  {a.name}
                  {a.id === state.facilitator_id && <span className="text-muted-foreground"> · facilitator</span>}
                  {a.role === "observer" && <span className="text-muted-foreground"> · observer</span>}
                </li>
              ))}
            </ul>
          </section>
        </aside>

        <div className="min-w-0 space-y-6">
          {state.section === "scorecard" && <ScorecardSection teamId={team.id} canEdit={canEdit} />}
          {state.section === "ids" && <IssuesSection teamId={team.id} canEdit={canEdit} />}
        </div>
      </div>
    </>
  );
}

const mmss = (seconds: number) => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;

/** Counts up from the server's section start. The server-vs-browser clock skew is measured when the state
 * arrives, so every screen shows the same time and a section never advances on its own. */
function SectionTimer({ state, receivedAt }: { state: MeetingState; receivedAt: number }) {
  const [now, setNow] = useState(receivedAt);
  useEffect(() => {
    const tick = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(tick);
  }, []);

  const skew = Date.parse(state.server_now) - receivedAt;
  const elapsed = Math.max(0, Math.floor((now + skew - Date.parse(state.section_started_at)) / 1000));
  const box = state.section_seconds[state.section];
  const over = elapsed > box;
  return (
    <p className={`mt-1 tabular-nums ${over ? "font-medium text-red-700" : "text-muted-foreground"}`}>
      {mmss(elapsed)} / {mmss(box)}
      {over && ` · over time by ${mmss(elapsed - box)}`}
    </p>
  );
}
