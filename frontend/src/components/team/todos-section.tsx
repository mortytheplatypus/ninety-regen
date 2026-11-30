"use client";

import { ListChecks } from "lucide-react";

import { companyDate, shortDate } from "@/lib/format";
import { useTodos, useTodoWrite } from "@/lib/queries";
import type { Todo, TodoList } from "@/lib/types";

import { SectionCard } from "./section-card";

export function TodosSection({ teamId, canEdit }: { teamId: string; canEdit: boolean }) {
  const query = useTodos(teamId);
  const write = useTodoWrite(teamId);
  const toggling = write.isPending && write.variables.kind === "done" ? write.variables : undefined;
  return (
    <SectionCard tone="todos" icon={ListChecks} title="To-Dos" aside={query.data && <CompletionNote data={query.data} />}>
      {query.isPending && <p className="text-sm">Loading…</p>}
      {query.isError && <p className="text-sm text-destructive">Couldn&apos;t load To-Dos: {query.error.message}</p>}
      {query.data?.todos.length === 0 && <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">No To-Dos.</p>}
      {query.data && query.data.todos.length > 0 && (
        <ul className="space-y-2">
          {query.data.todos.map((todo) => (
            <TodoRow
              key={todo.id}
              todo={todo}
              canEdit={canEdit}
              pending={toggling?.todoId === todo.id ? toggling.done : undefined}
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
}: {
  todo: Todo;
  canEdit: boolean;
  pending?: boolean; // the done state being saved, shown until the list reloads
  onToggle: (done: boolean) => void;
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
      <div className="shrink-0 text-right text-xs whitespace-nowrap">
        {todo.done_at ? (
          <span className="rounded-md bg-muted px-2 py-0.5 text-muted-foreground">Done {companyDate(todo.done_at)}</span>
        ) : (
          <span className={`rounded-md px-2 py-0.5 ${todo.overdue ? "bg-red-100 font-medium text-red-800" : "bg-muted text-muted-foreground"}`}>
            {todo.overdue ? "Overdue · " : "Due "}
            {shortDate(todo.due_date)}
          </span>
        )}
      </div>
    </li>
  );
}
