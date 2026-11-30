"""an Issue can come from an off-track Rock or an unfinished To-Do (as many Issues per source as it takes);
the source must be in the Issue's team"""
from alembic import op

revision = "005"
down_revision = "004"


def upgrade():
    op.execute("ALTER TABLE rocks ADD CONSTRAINT uq_rock_team UNIQUE (id, team_id)")
    op.execute("ALTER TABLE todos ADD CONSTRAINT uq_todo_team UNIQUE (id, team_id)")
    op.execute("ALTER TABLE issues ADD COLUMN source_rock_id text, ADD COLUMN source_todo_id text")
    # Skipped when the column is NULL (default MATCH SIMPLE), like the Measurable source.
    op.execute("ALTER TABLE issues ADD CONSTRAINT fk_issue_source_rock_same_team "
               "FOREIGN KEY (source_rock_id, team_id) REFERENCES rocks (id, team_id)")
    op.execute("ALTER TABLE issues ADD CONSTRAINT fk_issue_source_todo_same_team "
               "FOREIGN KEY (source_todo_id, team_id) REFERENCES todos (id, team_id)")


def downgrade():
    op.execute("ALTER TABLE issues DROP CONSTRAINT fk_issue_source_todo_same_team")
    op.execute("ALTER TABLE issues DROP CONSTRAINT fk_issue_source_rock_same_team")
    op.execute("ALTER TABLE issues DROP COLUMN source_todo_id, DROP COLUMN source_rock_id")
    op.execute("ALTER TABLE todos DROP CONSTRAINT uq_todo_team")
    op.execute("ALTER TABLE rocks DROP CONSTRAINT uq_rock_team")
