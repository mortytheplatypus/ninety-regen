"use client";

import { Check, CheckCircle2, CircleAlert, Plus, X } from "lucide-react";
import { Dialog } from "@base-ui/react/dialog";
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
  const [creating, setCreating] = useState(false);
  const query = useIssues(teamId, state);

  return (
    <SectionCard
      tone="issues"
      icon={CircleAlert}
      title={
        <>
          Issues
          {query.data && (
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                state === "open"
                  ? "bg-rose-100 text-rose-900"
                  : "bg-emerald-100 text-emerald-900"
              }`}
            >
              <span
                className={`size-1.5 rounded-full ${state === "open" ? "bg-rose-500" : "bg-emerald-600"}`}
              />
              {query.data.length} {state}
            </span>
          )}
        </>
      }
      aside={
        <div className="flex items-center gap-2">
          <div
            role="group"
            aria-label="Show Issues"
            className="relative grid grid-cols-2 rounded-full bg-muted p-0.5"
          >
            <span
              aria-hidden
              className={`absolute inset-y-0.5 left-0.5 w-[calc(50%-2px)] rounded-full shadow-sm transition-all duration-200 ${
                state === "open"
                  ? "translate-x-0 bg-amber-500"
                  : "translate-x-full bg-emerald-600"
              }`}
            />
            {(["open", "solved"] as const).map((s) => (
              <button
                key={s}
                type="button"
                aria-pressed={state === s}
                onClick={() => setState(s)}
                className={`relative z-10 flex items-center justify-center gap-1 rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                  state === s ? "text-white" : "text-muted-foreground hover:text-foreground"
                }`}
              >
                {s === "open" ? <CircleAlert className="size-3" /> : <CheckCircle2 className="size-3" />}
                {s === "open" ? "Open" : "Solved"}
              </button>
            ))}
          </div>
          {canEdit && (
            <Button size="sm" onClick={() => setCreating(true)}>
              <Plus /> Create issue
            </Button>
          )}
        </div>
      }
      neutral
    >
      <CreateIssueDialog
        teamId={teamId}
        open={creating}
        onClose={() => setCreating(false)}
      />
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
          {p} · {PRIORITIES.find((x) => x.value === p)?.label}
        </option>
      ))}
    </select>
  );
}

const PRIORITIES = [
  { value: 5, label: "Highest" },
  { value: 4, label: "High" },
  { value: 3, label: "Medium" },
  { value: 2, label: "Low" },
  { value: 1, label: "Lowest" },
];

function CreateIssueDialog({
  teamId,
  open,
  onClose,
}: {
  teamId: string;
  open: boolean;
  onClose: () => void;
}) {
  const write = useIssueWrite(teamId);
  const [priority, setPriority] = useState<number | null>(null);

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(o) => {
        if (!o) {
          setPriority(null);
          write.reset();
          onClose();
        }
      }}
    >
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 bg-black/40" />
        <Dialog.Viewport className="fixed inset-0 grid place-items-center p-4">
          <Dialog.Popup className="w-full max-w-md space-y-4 rounded-xl border bg-background p-5 shadow-lg">
            <form
              className="space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                const title =
                  new FormData(e.currentTarget).get("title")?.toString().trim() ?? "";
                write.mutate(
                  { kind: "create", title, priority },
                  {
                    onSuccess: () => {
                      setPriority(null);
                      onClose();
                    },
                  },
                );
              }}
            >
              <div className="space-y-1">
                <Dialog.Title className="text-base font-semibold">Create Issue</Dialog.Title>
                <Dialog.Description className="text-sm text-muted-foreground">
                  Name the problem, then say how urgent it is.
                </Dialog.Description>
              </div>
              <input
                name="title"
                autoFocus
                required
                maxLength={200}
                aria-label="Issue title"
                placeholder="What needs solving?"
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              />
              <fieldset className="space-y-2">
                <legend className="text-sm font-medium">Priority</legend>
                <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
                  {[{ value: null, label: "None" }, ...PRIORITIES.toReversed()].map((p) => (
                    <Button
                      key={p.label}
                      type="button"
                      size="sm"
                      variant={priority === p.value ? "default" : "outline"}
                      aria-pressed={priority === p.value}
                      onClick={() => setPriority(p.value)}
                      className="h-auto flex-col gap-0 py-1.5"
                    >
                      <span className="font-semibold tabular-nums">{p.value ?? "—"}</span>
                      <span className="text-[10px] font-normal opacity-80">{p.label}</span>
                    </Button>
                  ))}
                </div>
              </fieldset>
              {write.isError && (
                <p role="alert" className="text-sm text-destructive">
                  Couldn&apos;t add the Issue: {write.error.message}
                </p>
              )}
              <div className="flex justify-end gap-2">
                <Dialog.Close render={<Button type="button" variant="outline" />}>Cancel</Dialog.Close>
                <Button type="submit" disabled={write.isPending}>
                  <Check /> Confirm
                </Button>
              </div>
            </form>
          </Dialog.Popup>
        </Dialog.Viewport>
      </Dialog.Portal>
    </Dialog.Root>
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
        <span className="w-28 shrink-0 font-medium tabular-nums">
          {canEdit ? (
            <PrioritySelect
              value={issue.priority}
              label={`Priority of ${issue.title}`}
              onChange={(priority) =>
                write.mutate({ kind: "priority", issueId: issue.id, priority })
              }
            />
          ) : (
            <span
              title="Priority"
              className={`inline-block rounded-full px-2 py-0.5 text-xs ${
                (issue.priority ?? 0) >= 4
                  ? "bg-rose-100 text-rose-900"
                  : "bg-muted text-muted-foreground"
              }`}
            >
              {issue.priority ? `P${issue.priority}` : "—"}
            </span>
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
        <p role="alert" className="pl-[7.75rem] text-destructive">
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
      className="flex flex-wrap items-center gap-2 pl-[7.75rem]"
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
