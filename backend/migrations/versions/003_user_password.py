"""users sign in with email + password (scrypt hash; NULL = can't sign in)"""
from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    op.execute("ALTER TABLE users ADD COLUMN password_hash text")


def downgrade():
    op.execute("ALTER TABLE users DROP COLUMN password_hash")
