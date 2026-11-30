"use client";

import { Check, CheckCircle2, CircleAlert, Plus, X } from "lucide-react";
import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { companyDate, shortDate } from "@/lib/format";
import {
  useIssues,
  useIssueWrite,
  useMembers,
  useTodoWrite,
} from "@/lib/queries";
import { useUserId } from "@/lib/session";
import type { Issue } from "@/lib/types";

import { SectionCard } from "./section-card";

type State = "open" | "solved";

const FIELD = "rounded-md border bg-background px-2 py-1 text-sm";

export function IssuesSection({
  teamId,
  canEdit,
}: {
  teamId: string;
  canEdit: boolean;
}) {
  const [state, setState] = useState<State>("open");
  const query = useIssues(teamId, state);

  return (
    <SectionCard
      tone="issues"
      icon={CircleAlert}
      title={
        <>
          Issues
          {query.data && (
            <span className="rounded-full bg-rose-100 px-2 py-0.5 text-xs font-medium">
              {query.data.length} {state}
            </span>
          )}
        </>
      }
      aside={
        <div role="group" aria-label="Show Issues" className="flex gap-1">
          {(["open", "solved"] as const).map((s) => (
            <Button
              key={s}
              size="sm"
              variant={state === s ? "default" : "outline"}
              aria-pressed={state === s}
              onClick={() => setState(s)}
            >
              {s === "open" ? "Open" : "Solved"}
            </Button>
          ))}
        </div>
      }
    >
      {canEdit && state === "open" && <CreateIssueForm teamId={teamId} />}
      {query.isPending && <p className="text-sm">Loading…</p>}
      {query.isError && (
        <p className="text-sm text-destructive">
          Couldn&apos;t load Issues: {query.error.message}
        </p>
      )}
      {query.data?.length === 0 && (
        <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">
          No {state} Issues.
        </p>
      )}
      {query.data && query.data.length > 0 && (
        <ol className="space-y-2">
          {query.data.map((issue) => (
            <IssueRow
              key={issue.id}
              issue={issue}
              teamId={teamId}
              canEdit={canEdit && !issue.solved_at}
            />
          ))}
        </ol>
      )}
    </SectionCard>
  );
}

function PrioritySelect({
  value,
  onChange,
  label,
}: {
  value: number | null;
  onChange: (p: number | null) => void;
  label: string;
}) {
  return (
    <select
      aria-label={label}
      className={FIELD}
      value={value ?? ""}
      onChange={(e) =>
        onChange(e.target.value === "" ? null : Number(e.target.value))
      }
    >
      <option value="">—</option>
      {[5, 4, 3, 2, 1].map((p) => (
        <option key={p} value={p}>
          {p}
        </option>
      ))}
    </select>
  );
}

function CreateIssueForm({ teamId }: { teamId: string }) {
  const write = useIssueWrite(teamId);
  const [title, setTitle] = useState("");
  const [priority, setPriority] = useState<number | null>(null);

  return (
    <form
      className="flex flex-wrap items-center gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        write.mutate(
          { kind: "create", title: title.trim(), priority },
          {
            onSuccess: () => {
              setTitle("");
              setPriority(null);
            },
          },
        );
      }}
    >
      <input
        required
        maxLength={200}
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        placeholder="New Issue"
        aria-label="New Issue title"
        className={`min-w-48 flex-1 ${FIELD}`}
      />
      <PrioritySelect
        value={priority}
        onChange={setPriority}
        label="New Issue priority"
      />
      <Button
        type="submit"
        size="sm"
        disabled={write.isPending || !title.trim()}
      >
        <Plus /> Add Issue
      </Button>
      {write.isError && (
        <p role="alert" className="w-full text-sm text-destructive">
          Couldn&apos;t add the Issue: {write.error.message}
        </p>
      )}
    </form>
  );
}

function IssueRow({
  issue,
  teamId,
  canEdit,
}: {
  issue: Issue;
  teamId: string;
  canEdit: boolean;
}) {
  const write = useIssueWrite(teamId);
  const [solving, setSolving] = useState(false);

  return (
    <li className="space-y-2 rounded-lg border px-3 py-2 text-sm">
      <div className="flex gap-3">
        <span className="w-14 shrink-0 text-center font-medium tabular-nums">
          {canEdit ? (
            <PrioritySelect
              value={issue.priority}
              label={`Priority of ${issue.title}`}
              onChange={(priority) =>
                write.mutate({ kind: "priority", issueId: issue.id, priority })
              }
            />
          ) : (
            <span title="Priority">{issue.priority ?? "—"}</span>
          )}
        </span>
        <div className="min-w-0 flex-1 space-y-0.5">
          <div className="font-medium">{issue.title}</div>
          <div className="text-xs text-muted-foreground">
            {issue.owner_name}
            {issue.source &&
              ` · from ${issue.source.measurable_name}, week of ${shortDate(issue.source.week_start)}`}
            {issue.source_rock && ` · from Rock: ${issue.source_rock.rock_title}`}
            {issue.source_todo && ` · from To-Do: ${issue.source_todo.todo_title}`}
            {issue.solved_at && ` · solved ${companyDate(issue.solved_at)}`}
          </div>
          {issue.resolution_note && (
            <p className="text-muted-foreground">{issue.resolution_note}</p>
          )}
        </div>
        {canEdit && !solving && (
          <Button
            size="sm"
            variant="outline"
            className="shrink-0"
            onClick={() => setSolving(true)}
          >
            <CheckCircle2 /> Solve
          </Button>
        )}
      </div>
      {solving && (
        <SolveForm
          issue={issue}
          teamId={teamId}
          onDone={() => setSolving(false)}
        />
      )}
      {write.isError && (
        <p role="alert" className="pl-[4.25rem] text-destructive">
          Couldn&apos;t save: {write.error.message}
        </p>
      )}
    </li>
  );
}

/** Solving an Issue = the To-Do that resolves it. Creates the To-Do (due in 7 days), then marks the Issue solved with the To-Do as its note. */
function SolveForm({
  issue,
  teamId,
  onDone,
}: {
  issue: Issue;
  teamId: string;
  onDone: () => void;
}) {
  const write = useTodoWrite(teamId);
  const solve = useIssueWrite(teamId);
  const created = useRef(false); // a retry after a failed solve must not add the To-Do twice
  const members = useMembers(teamId);
  const userId = useUserId();
  // Owners: the team's Admins and Team Members (the server enforces this too).
  const owners = members.data?.filter((m) => m.role !== "observer") ?? [];
  const [title, setTitle] = useState("");
  const [ownerId, setOwnerId] = useState("");
  // Defaults to the caller when they can own To-Dos, else the first eligible member.
  const owner =
    ownerId || (owners.find((m) => m.id === userId) ?? owners[0])?.id || "";

  return (
    <form
      className="flex flex-wrap items-center gap-2 pl-[4.25rem]"
      onSubmit={(e) => {
        e.preventDefault();
        const text = title.trim();
        const finish = () =>
          solve.mutate(
            { kind: "solve", issueId: issue.id, note: text },
            { onSuccess: onDone },
          );
        if (created.current) return finish();
        write.mutate(
          { kind: "create", issueId: issue.id, title: text, ownerId: owner },
          {
            onSuccess: () => {
              created.current = true;
              finish();
            },
          },
        );
      }}
    >
      <input
        autoFocus
        required
        maxLength={200}
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        placeholder="To-Do that solves it (due in 7 days)"
        aria-label={`New To-Do for ${issue.title}`}
        className={`min-w-48 flex-1 ${FIELD}`}
      />
      <select
        aria-label="To-Do owner"
        className={FIELD}
        value={owner}
        onChange={(e) => setOwnerId(e.target.value)}
      >
        {owners.map((m) => (
          <option key={m.id} value={m.id}>
            {m.name}
          </option>
        ))}
      </select>
      <Button
        type="submit"
        size="sm"
        disabled={write.isPending || solve.isPending || !title.trim() || !owner}
      >
        <Check /> Solve
      </Button>
      <Button type="button" size="sm" variant="ghost" onClick={onDone}>
        <X /> Cancel
      </Button>
      {write.isError && (
        <p role="alert" className="w-full text-destructive">
          Couldn&apos;t add the To-Do: {write.error.message}
        </p>
      )}
      {solve.isError && (
        <p role="alert" className="w-full text-destructive">
          The To-Do was added but the Issue couldn&apos;t be marked solved:{" "}
          {solve.error.message}. Press Solve to retry.
        </p>
      )}
    </form>
  );
}
