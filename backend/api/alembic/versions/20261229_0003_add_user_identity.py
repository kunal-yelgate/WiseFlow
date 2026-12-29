"""Add external identity fields to users.

Revision ID: 20261229_0003
Revises: 20261228_0002
Create Date: 2026-12-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261229_0003"
down_revision: str | None = "20261228_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("auth_provider", sa.String(length=32), server_default="jwt", nullable=False)
        )
        batch_op.add_column(sa.Column("auth_subject", sa.String(length=255), nullable=True))
        batch_op.create_unique_constraint(
            "uq_users_auth_provider_subject",
            ["auth_provider", "auth_subject"],
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("uq_users_auth_provider_subject", type_="unique")
        batch_op.drop_column("auth_subject")
        batch_op.drop_column("auth_provider")
