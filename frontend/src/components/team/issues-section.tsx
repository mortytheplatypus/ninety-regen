"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { companyDate, shortDate } from "@/lib/format";
import { useIssues } from "@/lib/queries";
import type { Issue } from "@/lib/types";

type State = "open" | "solved";

export function IssuesSection({ teamId }: { teamId: string }) {
  const [state, setState] = useState<State>("open");
  const query = useIssues(teamId, state);

  return (
    <section className="space-y-3 rounded-lg border p-4">
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-semibold">Issues</h2>
        <div role="group" aria-label="Show Issues" className="flex gap-1">
          {(["open", "solved"] as const).map((s) => (
            <Button key={s} size="sm" variant={state === s ? "default" : "outline"} aria-pressed={state === s} onClick={() => setState(s)}>
              {s === "open" ? "Open" : "Solved"}
            </Button>
          ))}
        </div>
      </div>
      {query.isPending && <p className="text-sm">Loading…</p>}
      {query.isError && <p className="text-sm text-destructive">Couldn&apos;t load Issues: {query.error.message}</p>}
      {query.data?.length === 0 && <p className="text-sm text-muted-foreground">No {state} Issues.</p>}
      {query.data && query.data.length > 0 && (
        <ol className="divide-y">
          {query.data.map((issue) => (
            <IssueRow key={issue.id} issue={issue} />
          ))}
        </ol>
      )}
    </section>
  );
}

function IssueRow({ issue }: { issue: Issue }) {
  return (
    <li className="flex gap-3 py-2 text-sm">
      <span className="w-8 shrink-0 text-center font-medium tabular-nums" title="Priority">
        {issue.priority ?? "—"}
      </span>
      <div className="min-w-0 space-y-0.5">
        <div className="font-medium">{issue.title}</div>
        <div className="text-xs text-muted-foreground">
          {issue.owner_name}
          {issue.source && ` · from ${issue.source.measurable_name}, week of ${shortDate(issue.source.week_start)}`}
          {issue.solved_at && ` · solved ${companyDate(issue.solved_at)}`}
        </div>
        {issue.resolution_note && <p className="text-muted-foreground">{issue.resolution_note}</p>}
      </div>
    </li>
  );
}
