"use client";

import { shortDate } from "@/lib/format";
import { useRocks } from "@/lib/queries";
import type { Rock, RockStatus } from "@/lib/types";

const STATUS_LABEL: Record<RockStatus, string> = { on_track: "On track", off_track: "Off track", complete: "Complete" };
const STATUS_CLASS: Record<RockStatus, string> = {
  on_track: "bg-emerald-50 text-emerald-800",
  off_track: "bg-red-50 text-red-800",
  complete: "bg-muted text-foreground/70",
};

export function RocksSection({ teamId }: { teamId: string }) {
  const query = useRocks(teamId);
  return (
    <section className="space-y-3 rounded-lg border p-4">
      <h2 className="font-semibold">
        Rocks{query.data?.[0] && <span className="ml-2 text-sm font-normal text-muted-foreground">{query.data[0].quarter}</span>}
      </h2>
      {query.isPending && <p className="text-sm">Loading…</p>}
      {query.isError && <p className="text-sm text-destructive">Couldn&apos;t load Rocks: {query.error.message}</p>}
      {query.data?.length === 0 && <p className="text-sm text-muted-foreground">No Rocks this quarter.</p>}
      {query.data && query.data.length > 0 && (
        <ul className="divide-y">
          {query.data.map((rock) => (
            <RockRow key={rock.id} rock={rock} />
          ))}
        </ul>
      )}
    </section>
  );
}

function RockRow({ rock }: { rock: Rock }) {
  const done = rock.milestones.filter((m) => m.done).length;
  return (
    <li className="space-y-2 py-3 text-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="font-medium">{rock.title}</div>
          <div className="text-xs text-muted-foreground">{rock.owner_name}</div>
        </div>
        <span className={`shrink-0 rounded-md px-2 py-0.5 text-xs font-medium ${STATUS_CLASS[rock.status]}`}>
          {STATUS_LABEL[rock.status]}
        </span>
      </div>
      <div className="flex items-center gap-2">
        <div className="h-1.5 flex-1 rounded-full bg-muted" aria-hidden>
          <div className="h-full rounded-full bg-primary" style={{ width: `${rock.progress_percent}%` }} />
        </div>
        <span className="w-10 text-right text-xs tabular-nums">{rock.progress_percent}%</span>
      </div>
      {rock.milestones.length > 0 && (
        <details>
          <summary className="cursor-pointer text-xs text-muted-foreground">
            Milestones ({done}/{rock.milestones.length} done)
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
