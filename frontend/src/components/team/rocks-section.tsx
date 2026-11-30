"use client";

import { Mountain, Plus } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";

import { shortDate } from "@/lib/format";
import { useIssueWrite, useRocks } from "@/lib/queries";
import type { Rock, RockStatus } from "@/lib/types";

import { MakeIssueDialog } from "./make-issue-dialog";
import { SectionCard } from "./section-card";

const STATUS_LABEL: Record<RockStatus, string> = { on_track: "On track", off_track: "Off track", complete: "Complete" };
const BAR_CLASS: Record<RockStatus, string> = { on_track: "bg-emerald-500", off_track: "bg-red-500", complete: "bg-foreground/60" };
const STATUS_CLASS: Record<RockStatus, string> = {
  on_track: "bg-emerald-50 text-emerald-800",
  off_track: "bg-red-50 text-red-800",
  complete: "bg-muted text-foreground/70",
};

export function RocksSection({ teamId, canEdit }: { teamId: string; canEdit: boolean }) {
  const query = useRocks(teamId);
  const makeIssue = useIssueWrite(teamId);
  const [target, setTarget] = useState<Rock | null>(null);
  return (
    <SectionCard
      tone="rocks"
      icon={Mountain}
      title="Rocks"
      aside={query.data?.[0] && <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-medium text-amber-900">{query.data[0].quarter}</span>}
    >
      <MakeIssueDialog
        defaultTitle={target && `${target.title} – off track`}
        description="Create several smaller Issues to get this Rock back on track; name the specific problem."
        onClose={() => setTarget(null)}
        onCreate={(title) => {
          if (target) makeIssue.mutate({ kind: "fromRock", rockId: target.id, title });
          setTarget(null);
        }}
      />
      {makeIssue.isSuccess && (
        <p role="status" className="text-sm text-emerald-700">
          Issue added. Find it in the Issues tab; add more if the Rock needs several.
        </p>
      )}
      {makeIssue.isError && (
        <p role="alert" className="text-sm text-destructive">
          Couldn&apos;t make the Issue: {makeIssue.error.message}
        </p>
      )}
      {query.isPending && <p className="text-sm">Loading…</p>}
      {query.isError && <p className="text-sm text-destructive">Couldn&apos;t load Rocks: {query.error.message}</p>}
      {query.data?.length === 0 && <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">No Rocks this quarter.</p>}
      {query.data && query.data.length > 0 && (
        <ul className="space-y-3">
          {query.data.map((rock) => (
            <RockRow key={rock.id} rock={rock} onMakeIssue={canEdit && rock.status === "off_track" ? () => setTarget(rock) : undefined} />
          ))}
        </ul>
      )}
    </SectionCard>
  );
}

function RockRow({ rock, onMakeIssue }: { rock: Rock; onMakeIssue?: () => void }) {
  const done = rock.milestones.filter((m) => m.done).length;
  const next = rock.milestones.find((m) => !m.done);
  return (
    <li className="space-y-2 rounded-lg border p-3 text-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="font-medium">{rock.title}</div>
          <div className="text-xs text-muted-foreground">{rock.owner_name}</div>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {onMakeIssue && (
            <Button size="xs" variant="outline" onClick={onMakeIssue} aria-label={`Make an Issue from ${rock.title}`}>
              <Plus /> Issue
            </Button>
          )}
          <span className={`rounded-md px-2 py-0.5 text-xs font-medium ${STATUS_CLASS[rock.status]}`}>{STATUS_LABEL[rock.status]}</span>
        </div>
      </div>
      <div className="flex items-center gap-2">
        <div className="h-1.5 flex-1 rounded-full bg-muted" aria-hidden>
          <div className={`h-full rounded-full ${BAR_CLASS[rock.status]}`} style={{ width: `${rock.progress_percent}%` }} />
        </div>
        <span className="w-10 text-right text-xs tabular-nums">{rock.progress_percent}%</span>
      </div>
      {rock.milestones.length === 0 && <p className="text-xs text-muted-foreground">No milestones yet, so progress stays at 0%.</p>}
      {rock.milestones.length > 0 && (
        <details>
          <summary className="cursor-pointer text-xs text-muted-foreground">
            Milestones {done}/{rock.milestones.length} done
            {next && ` · Next: ${next.title} (${shortDate(next.due_date)})`}
          </summary>
          <ul className="mt-1 space-y-1 pl-4">
            {rock.milestones.map((m) => (
              <li key={m.id} className="flex justify-between gap-3 text-xs">
                <span className={m.done ? "text-muted-foreground line-through" : ""}>{m.title}</span>
                <span className={`shrink-0 ${m.past_due ? "font-medium text-red-700" : "text-muted-foreground"}`}>
                  {m.done ? "Done" : m.past_due ? `Past due · ${shortDate(m.due_date)}` : `Due ${shortDate(m.due_date)}`}
                </span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </li>
  );
}
