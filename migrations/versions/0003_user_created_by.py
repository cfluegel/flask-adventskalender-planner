"""Add creator reference to users."""

from alembic import op
import sqlalchemy as sa


revision = "0003_user_created_by"
down_revision = "0002_optional_email"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users",
        sa.Column("created_by_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_users_created_by_id_users",
        "users",
        "users",
        ["created_by_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade():
    op.drop_constraint(
        "fk_users_created_by_id_users",
        "users",
        type_="foreignkey",
    )
    op.drop_column("users", "created_by_id")
