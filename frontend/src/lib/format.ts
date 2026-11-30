import type { Goal } from "@/lib/types";

/** "2026-11-02" (a calendar date) -> "Nov 2". Built in UTC so no time zone can shift the day. */
export function shortDate(isoDate: string): string {
  const [y, m, d] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
}

export function formatValue(value: number | null, unit: string): string {
  if (value === null) return "";
  const n = value.toLocaleString("en-US", { maximumFractionDigits: 2 });
  if (unit === "%") return `${n}%`;
  if (unit === "$k") return `$${n}k`;
  if (unit === "hours") return `${n}h`;
  return n; // "count" and anything unknown
}

export function formatGoal(goal: Goal, unit: string): string {
  const f = (v: number | null) => formatValue(v, unit);
  switch (goal.type) {
    case "at_least":
      return `≥ ${f(goal.value)}`;
    case "at_most":
      return `≤ ${f(goal.value)}`;
    case "exactly":
      return `= ${f(goal.value)}`;
    case "between":
      return `${f(goal.min)} – ${f(goal.max)}`;
  }
}
