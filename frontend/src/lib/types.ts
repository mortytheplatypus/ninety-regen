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
  email: string;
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

export interface IssueSource {
  measurable_id: string;
  measurable_name: string;
  week_start: string;
}

export interface RockSource {
  rock_id: string;
  rock_title: string;
}

export interface TodoSource {
  todo_id: string;
  todo_title: string;
}

export interface Issue {
  id: string;
  title: string;
  owner_id: string;
  owner_name: string;
  priority: number | null;
  created_at: string;
  solved_at: string | null;
  resolution_note: string | null;
  source: IssueSource | null;
  source_rock: RockSource | null;
  source_todo: TodoSource | null;
}

export interface Todo {
  id: string;
  title: string;
  owner_id: string;
  owner_name: string;
  due_date: string;
  done_at: string | null;
  overdue: boolean;
  source_issue_id: string | null;
  source_issue_title: string | null;
}

export interface Completion {
  due: number;
  done: number;
  rate_percent: number;
  meets_target: boolean;
}

export interface TodoList {
  todos: Todo[];
  completion_week: string;
  completion: Completion | null;
}

export type RockStatus = "on_track" | "off_track" | "complete";

export interface Milestone {
  id: string;
  title: string;
  due_date: string;
  done: boolean;
  past_due: boolean;
}

export interface Rock {
  id: string;
  title: string;
  owner_id: string;
  owner_name: string;
  quarter: string;
  status: RockStatus;
  progress_percent: number;
  milestones: Milestone[];
}

export type Section = "scorecard" | "ids" | "conclude";

export interface MeetingState {
  id: string;
  team_id: string;
  facilitator_id: string;
  started_at: string;
  section: Section;
  section_started_at: string;
  timer_speed: number;
  timer_anchor_at: string;
  timer_anchor_seconds: number;
  server_now: string;
  section_seconds: Record<Section, number>;
  over_time: boolean;
  attendees: Member[];
  ratings: { user_id: string; rating: number }[];
  new_todos: { id: string; title: string; owner_name: string }[];
}

export interface EndedMeeting {
  id: string;
  started_at: string;
  ended_at: string;
}

export interface MeetingSummary {
  scorecard_week: string;
  measurable_status: Record<string, MeasurableStatus>;
  issues_solved: string[];
  todos_created: string[];
  attendee_ids: string[];
  rating: number | null;
}
