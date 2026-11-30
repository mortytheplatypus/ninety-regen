"""meeting timer speed: the timer is a line (anchor_seconds at anchor_at, then speed x real time), so changing speed never jumps"""
from alembic import op

revision = "004"
down_revision = "003"


def upgrade():
    # timer_anchor_at NULL = the anchor is the section start, so existing rows and the seed need no values.
    op.execute("ALTER TABLE meetings "
               "ADD COLUMN timer_speed int NOT NULL DEFAULT 1 CHECK (timer_speed IN (1, 10, 60, 120)), "
               "ADD COLUMN timer_anchor_at timestamptz, "
               "ADD COLUMN timer_anchor_seconds double precision NOT NULL DEFAULT 0")


def downgrade():
    op.execute("ALTER TABLE meetings DROP COLUMN timer_speed, DROP COLUMN timer_anchor_at, "
               "DROP COLUMN timer_anchor_seconds")
