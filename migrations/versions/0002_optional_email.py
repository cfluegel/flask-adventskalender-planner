"""Allow optional email addresses."""

from alembic import op
import sqlalchemy as sa


revision = "0002_optional_email"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("users", "email", existing_type=sa.String(length=255), nullable=True)


def downgrade():
    op.alter_column("users", "email", existing_type=sa.String(length=255), nullable=False)
