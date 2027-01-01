"""Faults of the site, each kept once with how often it happened.

Revision ID: 044
Revises: 043
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "044"
down_revision: Union[str, None] = "043"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    moment = sa.DateTime(timezone=True)
    op.create_table(
        "crashes",
        sa.Column("key", sa.Text, primary_key=True),
        *(sa.Column(name, sa.Text, nullable=False) for name in ("kind", "message", "place", "path", "version")),
        sa.Column("count", sa.Integer, nullable=False),
        sa.Column("first_at", moment, nullable=False),
        sa.Column("last_at", moment, nullable=False),
    )
    op.create_index("ix_crashes_last_at", "crashes", ["last_at"])


def downgrade() -> None:
    op.drop_table("crashes")
