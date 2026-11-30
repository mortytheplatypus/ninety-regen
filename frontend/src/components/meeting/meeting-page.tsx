"use client";

import { ArrowLeft, Play, Square, Users } from "lucide-react";
import { AlertDialog } from "@base-ui/react/alert-dialog";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { IssuesSection } from "@/components/team/issues-section";
import {
  ScorecardSection,
  STATUS_LABEL,
} from "@/components/team/scorecard-section";
import { TeamShell } from "@/components/team/team-page";
import { Button } from "@/components/ui/button";
import { SECTION_LABEL, shortDate, teamSlug } from "@/lib/format";
import {
  useActiveMeeting,
  useIssues,
  useMeetingSummary,
  useMeetingWrite,
  useScorecard,
  useTodos,
  useUsers,
} from "@/lib/queries";
import { useTeamSocket } from "@/lib/realtime";
import type { Me, MeetingState, Section, TeamRef } from "@/lib/types";

const AGENDA: Section[] = ["scorecard", "ids", "conclude"];

export function MeetingPage() {
  return <TeamShell>{(ctx) => <Meeting {...ctx} />}</TeamShell>;
}

function Meeting({
  team,
  me,
  canEdit,
}: {
  team: TeamRef;
  me: Me;
  canEdit: boolean;
}) {
  useTeamSocket(team.id); // section, timer, attendees and the sections' data all follow the server
  const meeting = useActiveMeeting(team.id);
  const write = useMeetingWrite(team.id);
  const { mutate } = write;
  const state = meeting.data;
  // The last meeting seen on this page: when the state turns null, that meeting has ended and we show its summary.
  const [lastId, setLastId] = useState<string | null>(null);
  if (state && state.id !== lastId) setLastId(state.id);

  // Opening this page while a meeting runs means attending it (once per meeting).
  const joined = useRef<string | null>(null);
  useEffect(() => {
    if (
      state &&
      joined.current !== state.id &&
      !state.attendees.some((a) => a.id === me.id)
    ) {
      joined.current = state.id;
      mutate({ kind: "join", meetingId: state.id });
    }
  }, [state, me.id, mutate]);

  const title = (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-2xl font-semibold">{team.name} · Level 10 Meeting</h1>
      <Link
        href={`/teams/${teamSlug(team.id)}`}
        className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden /> Back to team page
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
        {lastId ? (
          <MeetingSummaryView teamId={team.id} meetingId={lastId} />
        ) : (
          <p className="text-sm text-muted-foreground">
            No meeting is running for this team.
          </p>
        )}
        {canEdit && (
          <Button
            size="sm"
            disabled={write.isPending}
            onClick={() => mutate({ kind: "start" })}
          >
            <Play /> Start Level 10 Meeting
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
      {/* One bar for the whole meeting: agenda steps, timer, who is here, and the exit. Content gets the full width. */}
      <section
        aria-label="Meeting"
        className="flex flex-wrap items-center gap-x-6 gap-y-3 rounded-lg border p-3"
      >
        <ol aria-label="Agenda" className="flex flex-wrap items-center gap-1">
          {AGENDA.map((section, i) => {
            const current = section === state.section;
            const label = `${SECTION_LABEL[section]} · ${state.section_seconds[section] / 60} min`;
            const cls = `flex items-center gap-2 rounded-md px-3 py-1.5 text-sm ${current ? "bg-primary font-medium text-primary-foreground" : "text-muted-foreground"}`;
            return (
              <li key={section} aria-current={current ? "step" : undefined}>
                {isFacilitator && !current ? (
                  <button
                    type="button"
                    aria-label={`Go to ${SECTION_LABEL[section]}`}
                    disabled={write.isPending}
                    className={`${cls} hover:bg-muted hover:text-foreground disabled:opacity-50`}
                    onClick={() =>
                      mutate({ kind: "advance", meetingId: state.id, section })
                    }
                  >
                    <span className="tabular-nums">{i + 1}</span> {label}
                  </button>
                ) : (
                  <span className={cls}>
                    <span className="tabular-nums">{i + 1}</span> {label}
                    {current && (
                      <SectionTimer
                        state={state}
                        receivedAt={meeting.dataUpdatedAt}
                      />
                    )}
                  </span>
                )}
              </li>
            );
          })}
        </ol>

        <div className="ml-auto flex flex-wrap items-center gap-3">
          <p
            aria-label="Attendees"
            className="flex items-center gap-1.5 text-sm text-muted-foreground"
          >
            <Users className="size-4" aria-hidden />
            {state.attendees.length} here:{" "}
            {state.attendees
              .map(
                (a) =>
                  a.name +
                  (a.id === state.facilitator_id ? " (facilitator)" : "") +
                  (a.role === "observer" ? " (observer)" : ""),
              )
              .join(", ")}
          </p>
          {isFacilitator && (
            <EndMeeting
              pending={write.isPending}
              onEnd={() => mutate({ kind: "end", meetingId: state.id })}
            />
          )}
        </div>
      </section>

      <div className="min-w-0 space-y-6">
        {state.section === "scorecard" && (
          <ScorecardSection teamId={team.id} canEdit={canEdit} />
        )}
        {state.section === "ids" && (
          <IssuesSection teamId={team.id} canEdit={canEdit} />
        )}
        {state.section === "conclude" && (
          <Conclude
            state={state}
            canRate={canEdit && state.attendees.some((a) => a.id === me.id)}
            myRating={state.ratings.find((r) => r.user_id === me.id)?.rating}
            onRate={(rating) =>
              mutate({ kind: "rate", meetingId: state.id, rating })
            }
          />
        )}
      </div>
    </>
  );
}

const mmss = (seconds: number) =>
  `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;

/** Counts up from the server's section start. The server-vs-browser clock skew is measured when the state
 * arrives, so every screen shows the same time and a section never advances on its own. */
function SectionTimer({
  state,
  receivedAt,
}: {
  state: MeetingState;
  receivedAt: number;
}) {
  const [now, setNow] = useState(receivedAt);
  useEffect(() => {
    const tick = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(tick);
  }, []);

  const skew = Date.parse(state.server_now) - receivedAt;
  const elapsed = Math.max(
    0,
    Math.floor((now + skew - Date.parse(state.section_started_at)) / 1000),
  );
  const box = state.section_seconds[state.section];
  const over = elapsed > box;
  return (
    <p
      className={`tabular-nums ${over ? "font-medium text-red-200" : "text-primary-foreground/80"}`}
    >
      {mmss(elapsed)} / {mmss(box)}
      {over && ` · over time by ${mmss(elapsed - box)}`}
    </p>
  );
}

function Conclude({
  state,
  canRate,
  myRating,
  onRate,
}: {
  state: MeetingState;
  canRate: boolean;
  myRating?: number;
  onRate: (rating: number) => void;
}) {
  const names = new Map(state.attendees.map((a) => [a.id, a.name]));
  return (
    <section className="space-y-4 rounded-lg border p-4">
      <h2 className="font-semibold">Conclude</h2>
      <div className="space-y-1">
        <h3 className="text-sm font-medium">New To-Dos</h3>
        {state.new_todos.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No To-Dos were added in this meeting.
          </p>
        ) : (
          <ul className="list-disc pl-5 text-sm">
            {state.new_todos.map((t) => (
              <li key={t.id}>
                {t.title}{" "}
                <span className="text-muted-foreground">· {t.owner_name}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
      {canRate && (
        <div className="space-y-1">
          <h3 id="rate-label" className="text-sm font-medium">
            Rate this meeting
            {myRating ? " (you can change it until the meeting ends)" : ""}
          </h3>
          <div
            role="group"
            aria-labelledby="rate-label"
            className="flex flex-wrap gap-1"
          >
            {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => (
              <Button
                key={n}
                size="sm"
                variant={myRating === n ? "default" : "outline"}
                aria-pressed={myRating === n}
                onClick={() => onRate(n)}
              >
                {n}
              </Button>
            ))}
          </div>
        </div>
      )}
      <div className="space-y-1">
        <h3 className="text-sm font-medium">Ratings</h3>
        {state.ratings.length === 0 ? (
          <p className="text-sm text-muted-foreground">No ratings yet.</p>
        ) : (
          <ul className="text-sm">
            {state.ratings.map((r) => (
              <li key={r.user_id}>
                {names.get(r.user_id) ?? r.user_id}: {r.rating}
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}

/** The stored summary. It holds ids only, so names come from queries this team page already uses. */
function MeetingSummaryView({
  teamId,
  meetingId,
}: {
  teamId: string;
  meetingId: string;
}) {
  const summary = useMeetingSummary(meetingId);
  const scorecard = useScorecard(teamId);
  const solved = useIssues(teamId, "solved");
  const todos = useTodos(teamId);
  const users = useUsers();

  if (summary.isPending) return <p className="text-sm">Loading the summary…</p>;
  if (summary.isError)
    return (
      <p className="text-sm text-destructive">
        Couldn&apos;t load the summary: {summary.error.message}
      </p>
    );
  const s = summary.data;
  const nameOf = (
    list: { id: string; name?: string; title?: string }[] | undefined,
    id: string,
  ) => {
    const item = list?.find((x) => x.id === id);
    return item?.name ?? item?.title ?? id;
  };

  return (
    <section className="space-y-4 rounded-lg border p-4">
      <h2 className="font-semibold">Meeting summary</h2>
      <p className="text-sm">
        Rating: <span className="font-medium">{s.rating ?? "no ratings"}</span>{" "}
        · Attendees:{" "}
        {s.attendee_ids.map((id) => nameOf(users.data, id)).join(", ")}
      </p>
      <div className="space-y-1">
        <h3 className="text-sm font-medium">
          Scorecard, week of {shortDate(s.scorecard_week)}
        </h3>
        <ul className="text-sm">
          {Object.entries(s.measurable_status).map(([id, status]) => (
            <li key={id}>
              {nameOf(scorecard.data?.measurables, id)}:{" "}
              <span className={status === "off_track" ? "text-red-700" : ""}>
                {STATUS_LABEL[status]}
              </span>
            </li>
          ))}
        </ul>
      </div>
      <div className="space-y-1">
        <h3 className="text-sm font-medium">
          Issues solved ({s.issues_solved.length})
        </h3>
        <ul className="list-disc pl-5 text-sm">
          {s.issues_solved.map((id) => (
            <li key={id}>{nameOf(solved.data, id)}</li>
          ))}
        </ul>
      </div>
      <div className="space-y-1">
        <h3 className="text-sm font-medium">
          To-Dos created ({s.todos_created.length})
        </h3>
        <ul className="list-disc pl-5 text-sm">
          {s.todos_created.map((id) => (
            <li key={id}>{nameOf(todos.data?.todos, id)}</li>
          ))}
        </ul>
      </div>
    </section>
  );
}

/** Confirms before ending the meeting for everyone (replaces the browser's window.confirm). */
function EndMeeting({
  pending,
  onEnd,
}: {
  pending: boolean;
  onEnd: () => void;
}) {
  return (
    <AlertDialog.Root>
      <AlertDialog.Trigger
        render={<Button size="sm" variant="destructive" disabled={pending} />}
      >
        <Square /> End meeting
      </AlertDialog.Trigger>
      <AlertDialog.Portal>
        <AlertDialog.Backdrop className="fixed inset-0 bg-black/40" />
        <AlertDialog.Viewport className="fixed inset-0 grid place-items-center p-4">
          <AlertDialog.Popup className="w-full max-w-sm space-y-4 rounded-xl border bg-background p-5 shadow-lg">
            <div className="space-y-1">
              <AlertDialog.Title className="text-base font-semibold">
                End the meeting?
              </AlertDialog.Title>
              <AlertDialog.Description className="text-sm text-muted-foreground">
                The meeting ends for everyone.
              </AlertDialog.Description>
            </div>
            <div className="flex justify-end gap-2">
              <AlertDialog.Close render={<Button variant="outline" />}>
                Cancel
              </AlertDialog.Close>
              <AlertDialog.Close
                render={<Button variant="destructive" />}
                onClick={onEnd}
              >
                End meeting
              </AlertDialog.Close>
            </div>
          </AlertDialog.Popup>
        </AlertDialog.Viewport>
      </AlertDialog.Portal>
    </AlertDialog.Root>
  );
}
