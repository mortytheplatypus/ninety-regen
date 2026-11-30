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
