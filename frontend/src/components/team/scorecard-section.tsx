"use client";

import { Dialog } from "@base-ui/react/dialog";
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { formatGoal, formatValue, shortDate } from "@/lib/format";
import { useIssueWrite, useSaveScore, useScorecard } from "@/lib/queries";
import type { Goal, MeasurableStatus, Scorecard } from "@/lib/types";

export const STATUS_LABEL: Record<MeasurableStatus, string> = { on_track: "On track", off_track: "Off track", pending: "Pending" };
// Colour is never the only signal: each cell also carries the status as text (title / aria-label).
const STATUS_CLASS: Record<MeasurableStatus, string> = {
  on_track: "bg-emerald-50 text-emerald-800",
  off_track: "bg-red-50 text-red-800",
  pending: "bg-muted text-foreground/60",
};

// Spells out the goal's symbol (≥, ≤, =, a range) under the number.
const GOAL_WORD: Record<Goal["type"], string> = { at_least: "at least", at_most: "at most", exactly: "exactly", between: "between" };

export function ScorecardSection({ teamId, canEdit }: { teamId: string; canEdit: boolean }) {
  const query = useScorecard(teamId);
  const save = useSaveScore(teamId);
  const makeIssue = useIssueWrite(teamId);
  const making = makeIssue.isPending && makeIssue.variables?.kind === "fromCell" ? makeIssue.variables : undefined;
  return (
    <section className="space-y-3 rounded-lg border p-4">
      <h2 className="font-semibold">Scorecard</h2>
      {query.isPending && <p className="text-sm">Loading…</p>}
      {query.isError && <p className="text-sm text-destructive">Couldn&apos;t load the scorecard: {query.error.message}</p>}
      {query.data && (
        <ScorecardTable
          data={query.data}
          canEdit={canEdit}
          pending={save.isPending ? save.variables : undefined}
          onSave={(measurableId, week, value) => save.mutate({ measurableId, week, value })}
          making={making}
          onMakeIssue={(measurableId, week, title) => makeIssue.mutate({ kind: "fromCell", measurableId, week, title })}
        />
      )}
      {save.isError && (
        <p role="alert" className="text-sm text-destructive">
          Couldn&apos;t save the score: {save.error.message}
        </p>
      )}
      {makeIssue.isError && (
        <p role="alert" className="text-sm text-destructive">
          Couldn&apos;t make the Issue: {makeIssue.error.message}
        </p>
      )}
    </section>
  );
}

type SaveScore = (measurableId: string, week: string, value: number | null) => void;
type Cell = { measurableId: string; week: string };

function ScorecardTable({
  data,
  canEdit,
  pending,
  onSave,
  making,
  onMakeIssue,
}: {
  data: Scorecard;
  canEdit: boolean;
  pending?: Cell & { value: number | null };
  onSave: SaveScore;
  making?: Cell;
  onMakeIssue: (measurableId: string, week: string, title?: string) => void;
}) {
  const scroller = useRef<HTMLDivElement>(null);
  const [issueFor, setIssueFor] = useState<(Cell & { name: string }) | null>(null);
  // Narrow screens: start at the newest weeks.
  useEffect(() => {
    if (scroller.current) scroller.current.scrollLeft = scroller.current.scrollWidth;
  }, []);

  return (
    <div ref={scroller} className="overflow-x-auto">
      <MakeIssueDialog
        target={issueFor}
        onClose={() => setIssueFor(null)}
        onCreate={(title) => {
          if (issueFor) onMakeIssue(issueFor.measurableId, issueFor.week, title);
          setIssueFor(null);
        }}
      />
      <table className="w-full border-separate border-spacing-0 text-sm">
        <thead>
          <tr>
            <th
              title="A number the team tracks every week. The person under the name owns it."
              className="sticky left-0 min-w-44 rounded-tl-md bg-primary p-2 text-left font-medium text-primary-foreground"
            >
              Measurable
              <div className="text-[10px] font-normal text-primary-foreground/70">tracked weekly · owner</div>
            </th>
            <th
              title="The target each weekly score is compared with: meet it and the cell turns green, miss it and it turns red."
              className="border-r-2 border-background bg-primary p-2 text-left font-medium whitespace-nowrap text-primary-foreground"
            >
              Goal
              <div className="text-[10px] font-normal text-primary-foreground/70">weekly target</div>
            </th>
            {data.weeks.map((week, i) => (
              <th
                key={week}
                className={`bg-primary p-2 text-center font-medium whitespace-nowrap text-primary-foreground ${i === data.weeks.length - 1 ? "rounded-tr-md" : ""}`}
              >
                {shortDate(week)}
                {week === data.last_closed_week && <div className="text-[10px] font-normal">last week</div>}
                {week === data.current_week && <div className="text-[10px] font-normal">this week</div>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.measurables.map((m) => (
            <tr key={m.id}>
              <th scope="row" className="sticky left-0 border-b-2 border-background bg-muted p-2 text-left font-normal">
                <div className="font-semibold">{m.name}</div>
                <div className="text-xs text-muted-foreground">{m.owner_name}</div>
              </th>
              <td className="border-r-2 border-b-2 border-background bg-sky-50 p-2 whitespace-nowrap">
                <div className="font-medium text-sky-900 tabular-nums">{formatGoal(m.goal, m.unit)}</div>
                <div className="text-[10px] text-sky-700">{GOAL_WORD[m.goal.type]}</div>
              </td>
              {m.cells.map((cell) => {
                const saving = pending?.measurableId === m.id && pending.week === cell.week;
                const value = formatValue(saving ? pending.value : cell.value, m.unit);
                const label = `${m.name}, ${shortDate(cell.week)}: ${value || "no score"}, ${STATUS_LABEL[cell.status]}${cell.open_issue_id ? ", Issue open" : ""}`;
                const className = `rounded-md px-2 py-1.5 tabular-nums ${STATUS_CLASS[cell.status]} ${saving ? "opacity-50" : ""}`;
                return (
                  <td key={cell.week} className="p-1 text-center">
                    {canEdit ? (
                      <EditableScore
                        value={cell.value}
                        text={value}
                        label={label}
                        className={className}
                        onSave={(v) => onSave(m.id, cell.week, v)}
                      />
                    ) : (
                      <div title={label} aria-label={label} className={className}>
                        {value || "—"}
                      </div>
                    )}
                    {cell.open_issue_id ? (
                      <div className="mt-0.5 text-[10px] text-red-800" aria-hidden>
                        Issue open
                      </div>
                    ) : (
                      canEdit &&
                      cell.status === "off_track" && (
                        <button
                          type="button"
                          title="Make it an Issue"
                          aria-label={`Make it an Issue: ${m.name}, week of ${shortDate(cell.week)}`}
                          disabled={making?.measurableId === m.id && making.week === cell.week}
                          className="mt-0.5 text-[10px] text-red-800 underline underline-offset-2 hover:no-underline disabled:opacity-50"
                          onClick={() => setIssueFor({ measurableId: m.id, name: m.name, week: cell.week })}
                        >
                          + Issue
                        </button>
                      )
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** A score cell that turns into an input on click. Enter or leaving the field saves; Escape cancels; empty clears. */
function EditableScore({
  value,
  text,
  label,
  className,
  onSave,
}: {
  value: number | null;
  text: string;
  label: string;
  className: string;
  onSave: (value: number | null) => void;
}) {
  const [editing, setEditing] = useState(false);
  const cancelled = useRef(false);

  if (!editing) {
    return (
      <button
        type="button"
        title={label}
        aria-label={`${label}. Edit score`}
        className={`w-full cursor-text hover:ring-1 hover:ring-ring ${className}`}
        onClick={() => {
          cancelled.current = false;
          setEditing(true);
        }}
      >
        {text || "—"}
      </button>
    );
  }

  function commit(raw: string) {
    setEditing(false);
    if (cancelled.current) return;
    const next = raw.trim() === "" ? null : Number(raw);
    if (Number.isNaN(next) || next === value) return;
    onSave(next);
  }

  return (
    <input
      autoFocus
      type="number"
      step="any"
      defaultValue={value ?? ""}
      aria-label={`${label}. New score, empty to clear`}
      className="w-20 rounded-md border px-2 py-1 text-center tabular-nums"
      onKeyDown={(e) => {
        if (e.key === "Enter") e.currentTarget.blur();
        if (e.key === "Escape") {
          cancelled.current = true;
          e.currentTarget.blur();
        }
      }}
      onBlur={(e) => commit(e.currentTarget.value)}
    />
  );
}

/** "Make it an Issue": the default title is filled in and can be edited before the Issue is created. */
function MakeIssueDialog({
  target,
  onClose,
  onCreate,
}: {
  target: (Cell & { name: string }) | null;
  onClose: () => void;
  onCreate: (title: string | undefined) => void;
}) {
  const defaultTitle = target ? `${target.name} – week of ${shortDate(target.week)}, ${target.week.slice(0, 4)}` : "";
  return (
    <Dialog.Root open={target !== null} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 bg-black/40" />
        <Dialog.Viewport className="fixed inset-0 grid place-items-center p-4">
          <Dialog.Popup className="w-full max-w-md space-y-4 rounded-xl border bg-background p-5 shadow-lg">
            {/* Remounted per cell, so the field always starts from that cell's default title. */}
            <form
              key={target ? `${target.measurableId}-${target.week}` : "closed"}
              className="space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                const title = new FormData(e.currentTarget).get("title")?.toString().trim() ?? "";
                // Unchanged or blank: leave it to the server's default.
                onCreate(title && title !== defaultTitle ? title : undefined);
              }}
            >
              <div className="space-y-1">
                <Dialog.Title className="text-base font-semibold">Make it an Issue</Dialog.Title>
                <Dialog.Description className="text-sm text-muted-foreground">
                  Edit the title if you like; it starts with the default.
                </Dialog.Description>
              </div>
              <input
                name="title"
                autoFocus
                required
                maxLength={200}
                defaultValue={defaultTitle}
                aria-label="Issue title"
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              />
              <div className="flex justify-end gap-2">
                <Dialog.Close render={<Button type="button" variant="outline" />}>Cancel</Dialog.Close>
                <Button type="submit">Create Issue</Button>
              </div>
            </form>
          </Dialog.Popup>
        </Dialog.Viewport>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
