"""initial schema"""
from alembic import op

revision = "001"
down_revision = None

STATEMENTS = [
    """CREATE TABLE companies (
      id text PRIMARY KEY, name text NOT NULL, timezone text NOT NULL)""",
    """CREATE TABLE users (
      id text PRIMARY KEY, company_id text NOT NULL REFERENCES companies(id),
      name text NOT NULL, email text NOT NULL UNIQUE,
      role text NOT NULL CHECK (role IN ('admin','team_member','observer')))""",
    """CREATE TABLE teams (
      id text PRIMARY KEY, company_id text NOT NULL REFERENCES companies(id), name text NOT NULL)""",
    """CREATE TABLE team_memberships (
      team_id text NOT NULL REFERENCES teams(id), user_id text NOT NULL REFERENCES users(id),
      PRIMARY KEY (team_id, user_id))""",
    """CREATE TABLE measurables (
      id text PRIMARY KEY, team_id text NOT NULL REFERENCES teams(id),
      name text NOT NULL, owner_id text NOT NULL REFERENCES users(id), unit text NOT NULL,
      goal_type text NOT NULL CHECK (goal_type IN ('at_least','at_most','between','exactly')),
      goal_value numeric, goal_min numeric, goal_max numeric,
      CONSTRAINT goal_shape CHECK (
        CASE WHEN goal_type = 'between'
          THEN goal_value IS NULL AND goal_min IS NOT NULL AND goal_max IS NOT NULL AND goal_min <= goal_max
          ELSE goal_value IS NOT NULL AND goal_min IS NULL AND goal_max IS NULL END))""",
    """CREATE TABLE measurable_scores (
      measurable_id text NOT NULL REFERENCES measurables(id),
      week_start date NOT NULL CHECK (extract(isodow FROM week_start) = 1),
      value numeric NOT NULL,
      PRIMARY KEY (measurable_id, week_start))""",
    """CREATE TABLE rocks (
      id text PRIMARY KEY, team_id text NOT NULL REFERENCES teams(id), title text NOT NULL,
      owner_id text NOT NULL REFERENCES users(id), quarter text NOT NULL,
      status text NOT NULL CHECK (status IN ('on_track','off_track','complete')))""",
    """CREATE TABLE milestones (
      id text PRIMARY KEY, rock_id text NOT NULL REFERENCES rocks(id), title text NOT NULL,
      due_date date NOT NULL, done boolean NOT NULL)""",
    """CREATE TABLE issues (
      id text PRIMARY KEY, team_id text NOT NULL REFERENCES teams(id), title text NOT NULL,
      owner_id text NOT NULL REFERENCES users(id),
      priority int CHECK (priority BETWEEN 1 AND 5),
      created_at timestamptz NOT NULL, solved_at timestamptz, resolution_note text,
      source_measurable_id text REFERENCES measurables(id),
      source_week_start date CHECK (extract(isodow FROM source_week_start) = 1),
      UNIQUE (id, team_id),
      CONSTRAINT issue_source_both_or_none CHECK ((source_measurable_id IS NULL) = (source_week_start IS NULL)),
      CONSTRAINT issue_solved_needs_note CHECK (solved_at IS NULL OR btrim(coalesce(resolution_note, '')) <> ''))""",
    """CREATE UNIQUE INDEX uq_open_measurable_issue ON issues (source_measurable_id, source_week_start)
      WHERE solved_at IS NULL AND source_measurable_id IS NOT NULL""",
    # (source_issue_id, team_id) -> issues(id, team_id): the Issue must be in the same team.
    # Skipped when source_issue_id is NULL (default MATCH SIMPLE).
    """CREATE TABLE todos (
      id text PRIMARY KEY, team_id text NOT NULL REFERENCES teams(id), title text NOT NULL,
      owner_id text NOT NULL REFERENCES users(id), due_date date NOT NULL, done_at timestamptz,
      source_issue_id text, created_at timestamptz NOT NULL,
      FOREIGN KEY (source_issue_id, team_id) REFERENCES issues(id, team_id))""",
    """CREATE TABLE meetings (
      id text PRIMARY KEY, team_id text NOT NULL REFERENCES teams(id),
      facilitator_id text NOT NULL REFERENCES users(id),
      current_section text NOT NULL CHECK (current_section IN ('scorecard','ids','conclude')),
      section_started_at timestamptz NOT NULL, started_at timestamptz NOT NULL, ended_at timestamptz,
      summary jsonb,
      CHECK (ended_at IS NULL OR ended_at >= started_at))""",
    "CREATE UNIQUE INDEX uq_one_active_meeting ON meetings (team_id) WHERE ended_at IS NULL",
    """CREATE TABLE meeting_attendees (
      meeting_id text NOT NULL REFERENCES meetings(id), user_id text NOT NULL REFERENCES users(id),
      PRIMARY KEY (meeting_id, user_id))""",
    """CREATE TABLE meeting_ratings (
      meeting_id text NOT NULL REFERENCES meetings(id), user_id text NOT NULL REFERENCES users(id),
      rating int NOT NULL CHECK (rating BETWEEN 1 AND 10),
      PRIMARY KEY (meeting_id, user_id))""",
]


def upgrade():
    for s in STATEMENTS:
        op.execute(s)


def downgrade():
    op.execute("DROP SCHEMA public CASCADE")
    op.execute("CREATE SCHEMA public")
