"""an Issue's source Measurable must belong to the Issue's team (finding 8)"""
from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("ALTER TABLE measurables ADD CONSTRAINT uq_measurable_team UNIQUE (id, team_id)")
    op.execute("ALTER TABLE issues DROP CONSTRAINT issues_source_measurable_id_fkey")
    # Skipped when source_measurable_id is NULL (default MATCH SIMPLE), like todos -> issues.
    op.execute("ALTER TABLE issues ADD CONSTRAINT fk_issue_source_same_team "
               "FOREIGN KEY (source_measurable_id, team_id) REFERENCES measurables (id, team_id)")


def downgrade():
    op.execute("ALTER TABLE issues DROP CONSTRAINT fk_issue_source_same_team")
    op.execute("ALTER TABLE issues ADD CONSTRAINT issues_source_measurable_id_fkey "
               "FOREIGN KEY (source_measurable_id) REFERENCES measurables (id)")
    op.execute("ALTER TABLE measurables DROP CONSTRAINT uq_measurable_team")
