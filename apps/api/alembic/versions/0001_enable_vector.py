"""Enable pgvector.

Revision ID: 0001_enable_vector
Revises:
Create Date: 2026-06-22
"""

from alembic import op

revision = "0001_enable_vector"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade() -> None:
    # The extension can be shared by later tables; destructive removal is intentionally manual.
    pass
