"""A single night, one booking per room."""
from alembic import op
import sqlalchemy as sa

revision = "bookings"
down_revision = None


def upgrade():
    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("room", sa.Integer, nullable=False, unique=True),
    )


def downgrade():
    op.drop_table("bookings")
