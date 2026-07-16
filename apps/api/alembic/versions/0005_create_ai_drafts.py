"""Create AI drafts.

Revision ID: 0005_create_ai_drafts
Revises: 0004_create_emails_and_tickets
Create Date: 2026-07-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0005_create_ai_drafts"
down_revision = "0004_create_emails_and_tickets"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ai_drafts",
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("draft_body", sa.Text(), nullable=False),
        sa.Column("tone", sa.String(length=80), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("model_used", sa.String(length=120), nullable=False),
        sa.Column("sources_used", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["ticket_id"],
            ["tickets.id"],
            name=op.f("fk_ai_drafts_ticket_id_tickets"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_drafts")),
    )
    op.create_index(op.f("ix_ai_drafts_ticket_id"), "ai_drafts", ["ticket_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_ai_drafts_ticket_id"), table_name="ai_drafts")
    op.drop_table("ai_drafts")
