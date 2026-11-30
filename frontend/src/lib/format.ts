import type { Goal, Section } from "@/lib/types";

/** "2026-11-02" (a calendar date) -> "Nov 2". Built in UTC so no time zone can shift the day. */
export function shortDate(isoDate: string): string {
  const [y, m, d] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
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

/** An ISO timestamp as the company's calendar date, e.g. "Nov 2". */
export function companyDate(isoTimestamp: string): string {
  // shortcut: company time zone hard-coded (backend COMPANY_TZ); serve it from the API if it ever varies.
  return new Date(isoTimestamp).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "America/Chicago",
  });
}

export const SECTION_LABEL: Record<Section, string> = {
  scorecard: "Scorecard",
  ids: "IDS",
  conclude: "Conclude",
};

// URLs drop the "team_" prefix (/teams/ops); the API still uses the full id (team_ops).
export const teamSlug = (id: string): string => id.replace(/^team_/, "");
export const teamIdFromSlug = (slug: string): string => `team_${slug}`;
