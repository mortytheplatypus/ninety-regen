"use client";

import { useEffect, useRef, useState } from "react";

import { formatGoal, formatValue, shortDate } from "@/lib/format";
import { useSaveScore, useScorecard } from "@/lib/queries";
import type { MeasurableStatus, Scorecard } from "@/lib/types";

const STATUS_LABEL: Record<MeasurableStatus, string> = { on_track: "On track", off_track: "Off track", pending: "Pending" };
// Colour is never the only signal: each cell also carries the status as text (title / aria-label).
const STATUS_CLASS: Record<MeasurableStatus, string> = {
  on_track: "bg-emerald-50 text-emerald-800",
  off_track: "bg-red-50 text-red-800",
  pending: "bg-muted text-foreground/60",
};

export function ScorecardSection({ teamId, canEdit }: { teamId: string; canEdit: boolean }) {
  const query = useScorecard(teamId);
  const save = useSaveScore(teamId);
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
        />
      )}
      {save.isError && (
        <p role="alert" className="text-sm text-destructive">
          Couldn&apos;t save the score: {save.error.message}
        </p>
      )}
    </section>
  );
}

type SaveScore = (measurableId: string, week: string, value: number | null) => void;

function ScorecardTable({
  data,
  canEdit,
  pending,
  onSave,
}: {
  data: Scorecard;
  canEdit: boolean;
  pending?: { measurableId: string; week: string; value: number | null };
  onSave: SaveScore;
}) {
  const scroller = useRef<HTMLDivElement>(null);
  // Narrow screens: start at the newest weeks.
  useEffect(() => {
    if (scroller.current) scroller.current.scrollLeft = scroller.current.scrollWidth;
  }, []);

  return (
    <div ref={scroller} className="overflow-x-auto">
      <table className="w-full border-separate border-spacing-0 text-sm">
        <thead>
          <tr>
            <th className="sticky left-0 min-w-44 bg-background p-2 text-left font-medium">Measurable</th>
            <th className="p-2 text-left font-medium">Goal</th>
            {data.weeks.map((week) => (
              <th key={week} className="p-2 text-center font-medium whitespace-nowrap">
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
              <th scope="row" className="sticky left-0 bg-background p-2 text-left font-normal">
                <div className="font-medium">{m.name}</div>
                <div className="text-xs text-muted-foreground">{m.owner_name}</div>
              </th>
              <td className="p-2 whitespace-nowrap text-muted-foreground">{formatGoal(m.goal, m.unit)}</td>
              {m.cells.map((cell) => {
                const saving = pending?.measurableId === m.id && pending.week === cell.week;
                const value = formatValue(saving ? pending.value : cell.value, m.unit);
                const label = `${m.name}, ${shortDate(cell.week)}: ${value || "no score"}, ${STATUS_LABEL[cell.status]}`;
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
