"""Allow a note without requiring old bookings to have one."""
from alembic import op
import sqlalchemy as sa

revision = "note"
down_revision = "bookings"


def upgrade():
    op.add_column("bookings", sa.Column("note", sa.String(80), nullable=True))


def downgrade():
    op.drop_column("bookings", "note")
