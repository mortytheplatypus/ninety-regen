// Mirrors backend/app/api/schemas.py. Add a type here when a page first needs it.

export type Role = "admin" | "team_member" | "observer";

export interface TeamRef {
  id: string;
  name: string;
}

export interface Member {
  id: string;
  name: string;
  role: Role;
}

export interface Me extends Member {
  teams: TeamRef[];
}

export type MeasurableStatus = "on_track" | "off_track" | "pending";

export interface Goal {
  type: "at_least" | "at_most" | "between" | "exactly";
  value: number | null;
  min: number | null;
  max: number | null;
}

export interface ScoreCell {
  week: string;
  value: number | null;
  status: MeasurableStatus;
  open_issue_id: string | null;
}

export interface MeasurableRow {
  id: string;
  name: string;
  owner_name: string;
  unit: string;
  goal: Goal;
  cells: ScoreCell[];
}

export interface Scorecard {
  weeks: string[];
  current_week: string;
  last_closed_week: string;
  measurables: MeasurableRow[];
}
