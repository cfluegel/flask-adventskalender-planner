"""Add notify_by_email flag to users."""

from alembic import op
import sqlalchemy as sa


revision = "0004_user_email_notifications"
down_revision = "0003_user_created_by"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users",
        sa.Column("notify_by_email", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.alter_column("users", "notify_by_email", server_default=None)


def downgrade():
    op.drop_column("users", "notify_by_email")
