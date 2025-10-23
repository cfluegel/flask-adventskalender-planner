"""Add production status flag to advent days."""

from alembic import op
import sqlalchemy as sa


revision = "0005_advent_day_production_status"
down_revision = "0004_user_email_notifications"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "advent_days",
        sa.Column("production_ready", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.alter_column("advent_days", "production_ready", server_default=None)


def downgrade():
    op.drop_column("advent_days", "production_ready")
