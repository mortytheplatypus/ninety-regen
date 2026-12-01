"use client";

import { ListChecks, Plus } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";

import { companyDate, shortDate } from "@/lib/format";
import { useIssues, useIssueWrite, useTodos, useTodoWrite } from "@/lib/queries";
import type { Todo, TodoList } from "@/lib/types";

import { MakeIssueDialog } from "./make-issue-dialog";
import { SectionCard } from "./section-card";

export function TodosSection({ teamId, canEdit }: { teamId: string; canEdit: boolean }) {
  const query = useTodos(teamId);
  const write = useTodoWrite(teamId);
  const makeIssue = useIssueWrite(teamId);
  // A To-Do that became an Issue (open or solved) leaves this list; the Issue carries it from here.
  const open = useIssues(teamId, "open");
  const solved = useIssues(teamId, "solved");
  const issued = new Set([...(open.data ?? []), ...(solved.data ?? [])].map((i) => i.source_todo?.todo_id));
  const todos = query.data?.todos.filter((t) => !issued.has(t.id));
  const [target, setTarget] = useState<Todo | null>(null);
  const toggling = write.isPending && write.variables.kind === "done" ? write.variables : undefined;
  return (
    <SectionCard tone="todos" icon={ListChecks} title="To-Dos" aside={query.data && <CompletionNote data={query.data} />}>
      <MakeIssueDialog
        defaultTitle={target && `To-Do not done: ${target.title}`}
        description="Why isn't it done? Name the problem. The To-Do then moves to the Issues tab."
        onClose={() => setTarget(null)}
        onCreate={(title) => {
          if (target) makeIssue.mutate({ kind: "fromTodo", todoId: target.id, title });
          setTarget(null);
        }}
      />
      {makeIssue.isSuccess && (
        <p role="status" className="text-sm text-emerald-700">
          Issue added. Find it in the Issues tab.
        </p>
      )}
      {makeIssue.isError && (
        <p role="alert" className="text-sm text-destructive">
          Couldn&apos;t make the Issue: {makeIssue.error.message}
        </p>
      )}
      {query.isPending && <p className="text-sm">Loading…</p>}
      {query.isError && <p className="text-sm text-destructive">Couldn&apos;t load To-Dos: {query.error.message}</p>}
      {todos?.length === 0 && <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">No To-Dos.</p>}
      {todos && todos.length > 0 && (
        <ul className="space-y-2">
          {todos.map((todo) => (
            <TodoRow
              key={todo.id}
              todo={todo}
              canEdit={canEdit}
              pending={toggling?.todoId === todo.id ? toggling.done : undefined}
              onMakeIssue={canEdit && todo.overdue && !todo.done_at ? () => setTarget(todo) : undefined}
              onToggle={(done) => write.mutate({ kind: "done", todoId: todo.id, done })}
            />
          ))}
        </ul>
      )}
      {write.isError && (
        <p role="alert" className="text-sm text-destructive">
          Couldn&apos;t update the To-Do: {write.error.message}
        </p>
      )}
    </SectionCard>
  );
}

function CompletionNote({ data }: { data: TodoList }) {
  const week = `week of ${shortDate(data.completion_week)}`;
  if (!data.completion) return <p className="text-sm text-muted-foreground">Last week ({week}): nothing was due.</p>;
  const { done, due, rate_percent, meets_target } = data.completion;
  return (
    <p className="text-sm">
      Last week ({week}): {done}/{due} done,{" "}
      <span className={meets_target ? "font-medium text-emerald-700" : "font-medium text-red-700"}>
        {rate_percent}% ({meets_target ? "meets target" : "below target"})
      </span>
    </p>
  );
}

function TodoRow({
  todo,
  canEdit,
  pending,
  onToggle,
  onMakeIssue,
}: {
  todo: Todo;
  canEdit: boolean;
  pending?: boolean; // the done state being saved, shown until the list reloads
  onToggle: (done: boolean) => void;
  onMakeIssue?: () => void; // only for an overdue To-Do that isn't done
}) {
  return (
    <li className={`flex items-start justify-between gap-3 rounded-lg border px-3 py-2 text-sm ${todo.overdue && !todo.done_at ? "border-red-200 bg-red-50/50" : ""}`}>
      {canEdit && (
        <input
          type="checkbox"
          className="mt-1 size-4 shrink-0 accent-violet-600"
          checked={pending ?? todo.done_at !== null}
          disabled={pending !== undefined}
          aria-label={`Done: ${todo.title}`}
          onChange={(e) => onToggle(e.target.checked)}
        />
      )}
      <div className="min-w-0 flex-1 space-y-0.5">
        <div className={todo.done_at ? "text-muted-foreground line-through" : "font-medium"}>{todo.title}</div>
        <div className="text-xs text-muted-foreground">
          {todo.owner_name}
          {todo.source_issue_title && ` · from Issue: ${todo.source_issue_title}`}
        </div>
      </div>
      <div className="flex shrink-0 flex-col items-end gap-1 text-right text-xs whitespace-nowrap">
        {todo.done_at ? (
          <span className="rounded-md bg-muted px-2 py-0.5 text-muted-foreground">Done {companyDate(todo.done_at)}</span>
        ) : (
          <span className={`rounded-md px-2 py-0.5 ${todo.overdue ? "bg-red-100 font-medium text-red-800" : "bg-muted text-muted-foreground"}`}>
            {todo.overdue ? "Overdue · " : "Due "}
            {shortDate(todo.due_date)}
          </span>
        )}
        {onMakeIssue && (
          <Button size="xs" variant="outline" onClick={onMakeIssue} aria-label={`Make an Issue from ${todo.title}`}>
            <Plus /> Issue
          </Button>
        )}
      </div>
    </li>
  );
}
