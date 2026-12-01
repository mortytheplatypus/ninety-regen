"use client";

import {
  ArrowLeft,
  Check,
  Flag,
  ListChecks,
  Play,
  SkipForward,
  Square,
  Users,
} from "lucide-react";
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
import { SECTION_LABEL, companyDate, shortDate, teamSlug } from "@/lib/format";
import {
  useActiveMeeting,
  useEndedMeetings,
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
  const [endOpen, setEndOpen] = useState(false);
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
        {!lastId && (
          <p className="text-sm text-muted-foreground">
            No meeting is running for this team.
          </p>
        )}
        <PastMeetings teamId={team.id} initialOpenId={lastId} />
        {canEdit && !lastId && (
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
  const cur = AGENDA.indexOf(state.section);
  return (
    <>
      {title}
      {error}
      <div className="grid items-start gap-6 md:grid-cols-[16rem_minmax(0,1fr)_13rem]">
        {/* Left: the agenda as a vertical list. */}
        <aside aria-label="Meeting" className="space-y-3">
          <p className="flex items-center gap-1.5 text-sm font-medium text-emerald-700">
            <span
              aria-hidden
              className="size-2 animate-pulse rounded-full bg-emerald-500"
            />
            In progress
          </p>
          <ol aria-label="Agenda" className="space-y-2">
            {AGENDA.map((section, i) => {
              const current = section === state.section;
              const passed = i < cur;
              const body = (
                <>
                  <span className="flex items-center gap-2 text-sm font-medium">
                    <span
                      aria-hidden
                      className={`grid size-5 place-items-center rounded-full text-xs ${current ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"}`}
                    >
                      {passed ? <Check className="size-3" /> : i + 1}
                    </span>
                    {SECTION_LABEL[section]}
                    <span className="ml-auto text-xs font-normal text-muted-foreground">
                      {state.section_seconds[section] / 60} min
                    </span>
                  </span>
                </>
              );
              const cls = `block w-full space-y-2 rounded-lg border p-3 text-left ${current ? "border-primary bg-muted/50" : passed ? "text-muted-foreground" : ""}`;
              return (
                <li key={section} aria-current={current ? "step" : undefined}>
                  {isFacilitator && !current ? (
                    <button
                      type="button"
                      aria-label={`Go to ${SECTION_LABEL[section]}`}
                      disabled={write.isPending}
                      className={`${cls} hover:bg-muted disabled:opacity-50`}
                      onClick={() =>
                        mutate({
                          kind: "advance",
                          meetingId: state.id,
                          section,
                        })
                      }
                    >
                      {body}
                    </button>
                  ) : (
                    <div className={cls}>{body}</div>
                  )}
                </li>
              );
            })}
          </ol>
        </aside>

        {/* Middle: the current part with its timer. */}
        <div className="min-w-0 space-y-3">
          <section
            aria-label="Current part"
            className="space-y-3 rounded-lg border p-4"
          >
            <h2 className="flex items-center gap-2 text-sm font-semibold">
              <span
                aria-hidden
                className="grid size-5 place-items-center rounded-full bg-primary text-xs text-primary-foreground"
              >
                {cur + 1}
              </span>
              {SECTION_LABEL[state.section]}
              <span className="ml-auto text-xs font-normal text-muted-foreground">
                {state.section_seconds[state.section] / 60} min
              </span>
            </h2>
            <div className="flex items-end gap-2">
              <div className="flex-1">
                <SectionTimer
                  key={state.section} // new section = new timer from 0
                  state={state}
                  receivedAt={meeting.dataUpdatedAt}
                  onSpeed={
                    isFacilitator
                      ? (speed) =>
                          mutate({ kind: "speed", meetingId: state.id, speed })
                      : undefined
                  }
                />
              </div>
              {isFacilitator && (
                <Button
                  size="icon"
                  variant="outline"
                  disabled={write.isPending}
                  title={
                    AGENDA[cur + 1]
                      ? `End ${SECTION_LABEL[state.section]}, start ${SECTION_LABEL[AGENDA[cur + 1]]}`
                      : `End ${SECTION_LABEL[state.section]} and the meeting`
                  }
                  aria-label={`End part: ${SECTION_LABEL[state.section]}`}
                  onClick={() =>
                    AGENDA[cur + 1]
                      ? mutate({
                          kind: "advance",
                          meetingId: state.id,
                          section: AGENDA[cur + 1],
                        })
                      : setEndOpen(true)
                  }
                >
                  {AGENDA[cur + 1] ? <SkipForward /> : <Flag />}
                </Button>
              )}
            </div>
          </section>
          {isFacilitator && (
            <>
              <Button
                size="sm"
                variant="destructive"
                className="w-full"
                disabled={write.isPending}
                onClick={() => setEndOpen(true)}
              >
                <Square /> End meeting
              </Button>
              <EndMeeting
                open={endOpen}
                onOpenChange={setEndOpen}
                onEnd={() => mutate({ kind: "end", meetingId: state.id })}
              />
            </>
          )}
        </div>

        {/* Right: who is in the meeting. */}
        <section
          aria-label="Participants"
          className="space-y-3 rounded-lg border p-4"
        >
          <h2 className="flex items-center gap-2 text-sm font-semibold">
            <Users className="size-4" aria-hidden /> Participants (
            {state.attendees.length})
          </h2>
          <ul className="max-h-48 space-y-2 overflow-y-auto pr-1 text-sm">
            {state.attendees.map((a) => (
              <li key={a.id} className="flex items-center gap-2">
                <span
                  aria-hidden
                  className="grid size-7 shrink-0 place-items-center rounded-full bg-muted text-xs font-medium"
                >
                  {a.name
                    .split(" ")
                    .map((w) => w[0])
                    .join("")
                    .slice(0, 2)}
                </span>
                <span className="min-w-0">
                  <span className="block truncate">{a.name}</span>
                  <span className="block text-xs text-muted-foreground">
                    {a.id === state.facilitator_id
                      ? "Facilitator"
                      : a.role === "observer"
                        ? "Observer"
                        : "Member"}
                  </span>
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>

      {/* Below: the active part, full width. */}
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

const SPEEDS = [1, 10, 60, 120];

/** The server owns the timer: a reading (timer_anchor_seconds) at an instant (timer_anchor_at), then real time
 * x timer_speed. The server-vs-browser clock skew is measured once, so every screen shows the same time, a speed
 * change never jumps, and a section never advances on its own. */
function SectionTimer({
  state,
  receivedAt,
  onSpeed,
}: {
  state: MeetingState;
  receivedAt: number;
  onSpeed?: (speed: number) => void; // facilitator only
}) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    // Fast enough that 60x/120x look smooth instead of hopping a minute per tick.
    const tick = setInterval(() => setNow(Date.now()), 100);
    return () => clearInterval(tick);
  }, []);

  // Measured once: refetches (websocket updates) would otherwise re-measure it with different latency and nudge the timer.
  const [skew] = useState(() => Date.parse(state.server_now) - receivedAt);
  const elapsed = Math.max(
    0,
    Math.floor(
      state.timer_anchor_seconds +
        ((now + skew - Date.parse(state.timer_anchor_at)) / 1000) *
          state.timer_speed,
    ),
  );
  const box = state.section_seconds[state.section];
  const over = elapsed > box;
  return (
    <div className="space-y-1">
      <p
        className={`text-lg font-semibold tabular-nums ${over ? "text-red-700" : ""}`}
      >
        {mmss(elapsed)}{" "}
        <span className="text-xs font-normal text-muted-foreground">
          / {mmss(box)}
          {over && ` · over by ${mmss(elapsed - box)}`}
        </span>
      </p>
      <div className="h-1.5 rounded-full bg-muted" aria-hidden>
        <div
          className={`h-full rounded-full ${over ? "bg-red-600" : "bg-primary"}`}
          style={{ width: `${Math.min(100, (elapsed / box) * 100)}%` }}
        />
      </div>
      {onSpeed ? (
        <div
          role="group"
          aria-label="Timer speed"
          className="flex items-center gap-1 pt-1"
        >
          <span className="mr-1 text-xs text-muted-foreground">Speed</span>
          {SPEEDS.map((n) => (
            <Button
              key={n}
              size="xs"
              variant={state.timer_speed === n ? "default" : "outline"}
              aria-pressed={state.timer_speed === n}
              onClick={() => onSpeed(n)}
            >
              {n}×
            </Button>
          ))}
        </div>
      ) : (
        state.timer_speed !== 1 && (
          <p className="pt-1 text-xs text-muted-foreground">
            Speed {state.timer_speed}×
          </p>
        )
      )}
    </div>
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
  const ratingOf = new Map(state.ratings.map((r) => [r.user_id, r.rating]));
  const average = state.ratings.length
    ? state.ratings.reduce((sum, r) => sum + r.rating, 0) / state.ratings.length
    : null;
  return (
    <section className="space-y-6 rounded-lg border p-5">
      <div>
        <h2 className="text-lg font-semibold">Conclude</h2>
        <p className="text-sm text-muted-foreground">
          Recap the new To-Dos, then everyone rates the meeting from 1 to 10.
        </p>
      </div>

      <div className="grid gap-8 md:grid-cols-2">
        <div className="space-y-3">
          <h3 className="flex items-center gap-2 text-sm font-semibold">
            <ListChecks className="size-4" aria-hidden /> New To-Dos
            <span className="rounded-full bg-muted px-2 py-0.5 text-xs font-normal">
              {state.new_todos.length}
            </span>
          </h3>
          {state.new_todos.length === 0 ? (
            <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">
              No To-Dos were added in this meeting.
            </p>
          ) : (
            <ul className="space-y-2">
              {state.new_todos.map((t) => (
                <li
                  key={t.id}
                  className="flex items-center justify-between gap-3 rounded-lg border px-3 py-2 text-sm"
                >
                  <span className="min-w-0 font-medium">{t.title}</span>
                  <span className="shrink-0 rounded-full bg-muted px-2.5 py-0.5 text-xs">
                    {t.owner_name}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="space-y-4">
          {canRate && (
            <div className="space-y-2">
              <h3 id="rate-label" className="text-sm font-semibold">
                Rate this meeting
              </h3>
              <div
                role="group"
                aria-labelledby="rate-label"
                className="grid grid-cols-10 gap-1"
              >
                {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => (
                  <Button
                    key={n}
                    size="lg"
                    variant={myRating === n ? "default" : "outline"}
                    aria-pressed={myRating === n}
                    className="tabular-nums"
                    onClick={() => onRate(n)}
                  >
                    {n}
                  </Button>
                ))}
              </div>
              <p className="flex justify-between text-xs text-muted-foreground">
                <span>1 · Poor</span>
                <span>10 · Great</span>
              </p>
              {myRating ? (
                <p className="text-xs text-muted-foreground">
                  You rated {myRating}. You can change it until the meeting
                  ends.
                </p>
              ) : null}
            </div>
          )}

          <div className="space-y-2">
            <h3 className="flex items-center justify-between text-sm font-semibold">
              <span>
                Ratings · {state.ratings.length} of {state.attendees.length}
              </span>
              {average !== null && (
                <span className="text-xs font-normal text-muted-foreground">
                  Average{" "}
                  <span className="text-base font-semibold text-foreground tabular-nums">
                    {average.toFixed(1)}
                  </span>
                </span>
              )}
            </h3>
            <ul className="divide-y rounded-lg border text-sm">
              {state.attendees.map((a) => {
                const r = ratingOf.get(a.id);
                return (
                  <li
                    key={a.id}
                    className="flex items-center justify-between px-3 py-1.5"
                  >
                    <span>{a.name}</span>
                    {r ? (
                      <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-800 tabular-nums">
                        {r}
                      </span>
                    ) : (
                      <span className="text-xs text-muted-foreground">
                        {a.role === "observer" ? "Observer" : "Waiting…"}
                      </span>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}

/** Ended meetings, newest first; pick one to read its stored summary. */
function PastMeetings({
  teamId,
  initialOpenId,
}: {
  teamId: string;
  initialOpenId: string | null;
}) {
  const ended = useEndedMeetings(teamId);
  const [openId, setOpenId] = useState<string | null>(initialOpenId);

  if (!ended.data?.length && !openId) return null;
  return (
    <section className="space-y-4">
      <div className="space-y-2">
        <h2 className="text-lg font-semibold">Past meetings</h2>
        <div
          role="group"
          aria-label="Past meetings"
          className="flex flex-wrap gap-2"
        >
          {ended.data?.map((m) => (
            <Button
              key={m.id}
              size="sm"
              variant={openId === m.id ? "default" : "outline"}
              aria-pressed={openId === m.id}
              onClick={() => setOpenId(openId === m.id ? null : m.id)}
            >
              {companyDate(m.ended_at)}
            </Button>
          ))}
        </div>
        {!openId && (
          <p className="text-sm text-muted-foreground">
            Select a meeting to see its summary.
          </p>
        )}
      </div>
      {openId && <MeetingSummaryView teamId={teamId} meetingId={openId} />}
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

  const chip: Record<string, string> = {
    on_track: "bg-emerald-50 text-emerald-800",
    off_track: "bg-red-50 text-red-800",
    pending: "bg-muted text-muted-foreground",
  };
  const stat = (label: string, value: string | number) => (
    <div className="rounded-lg border bg-background p-4">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="text-3xl font-semibold tabular-nums">{value}</p>
    </div>
  );
  const empty = (text: string) => (
    <p className="rounded-lg border border-dashed p-3 text-sm text-muted-foreground">
      {text}
    </p>
  );

  return (
    <section className="space-y-6 rounded-lg border bg-muted/60 p-5">
      <div>
        <h2 className="text-lg font-semibold">Meeting summary</h2>
        <p className="mt-2 flex flex-wrap items-center gap-2 text-sm">
          <Users className="size-4 text-muted-foreground" aria-hidden />
          {s.attendee_ids.map((id) => (
            <span
              key={id}
              className="rounded-full bg-muted px-2.5 py-0.5 text-xs"
            >
              {nameOf(users.data, id)}
            </span>
          ))}
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        {stat(
          "Average rating",
          s.rating === null ? "—" : `${Number(s.rating.toFixed(1))} / 10`,
        )}
        {stat("Issues solved", s.issues_solved.length)}
        {stat("To-Dos created", s.todos_created.length)}
      </div>

      <div className="grid gap-8 md:grid-cols-3">
        <div className="space-y-2">
          <h3 className="text-sm font-semibold">
            Scorecard · week of {shortDate(s.scorecard_week)}
          </h3>
          <ul className="divide-y rounded-lg border bg-background text-sm">
            {Object.entries(s.measurable_status).map(([id, status]) => (
              <li
                key={id}
                className="flex items-center justify-between gap-3 px-3 py-2"
              >
                <span>{nameOf(scorecard.data?.measurables, id)}</span>
                <span
                  className={`shrink-0 rounded-md px-2 py-0.5 text-xs font-medium ${chip[status]}`}
                >
                  {STATUS_LABEL[status]}
                </span>
              </li>
            ))}
          </ul>
        </div>
        <div className="space-y-2">
          <h3 className="text-sm font-semibold">Issues solved</h3>
          {s.issues_solved.length === 0 ? (
            empty("No Issues were solved.")
          ) : (
            <ul className="divide-y rounded-lg border bg-background text-sm">
              {s.issues_solved.map((id) => (
                <li key={id} className="px-3 py-2">
                  {nameOf(solved.data, id)}
                </li>
              ))}
            </ul>
          )}
        </div>
        <div className="space-y-2">
          <h3 className="text-sm font-semibold">To-Dos created</h3>
          {s.todos_created.length === 0 ? (
            empty("No To-Dos were created.")
          ) : (
            <ul className="divide-y rounded-lg border bg-background text-sm">
              {s.todos_created.map((id) => (
                <li key={id} className="px-3 py-2">
                  {nameOf(todos.data?.todos, id)}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  );
}

/** Confirms before ending the meeting for everyone (replaces the browser's window.confirm). */
function EndMeeting({
  open,
  onOpenChange,
  onEnd,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onEnd: () => void;
}) {
  return (
    <AlertDialog.Root open={open} onOpenChange={onOpenChange}>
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
