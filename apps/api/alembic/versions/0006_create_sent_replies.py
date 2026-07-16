"""Create sent replies.

Revision ID: 0006_create_sent_replies
Revises: 0005_create_ai_drafts
Create Date: 2026-07-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0006_create_sent_replies"
down_revision = "0005_create_ai_drafts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("emails", sa.Column("rfc_message_id", sa.String(length=998), nullable=True))
    op.create_table(
        "sent_replies",
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sent_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("final_body", sa.Text(), nullable=False),
        sa.Column("gmail_message_id", sa.String(length=128), nullable=False),
        sa.Column("gmail_thread_id", sa.String(length=128), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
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
            ["sent_by"],
            ["users.id"],
            name=op.f("fk_sent_replies_sent_by_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["ticket_id"],
            ["tickets.id"],
            name=op.f("fk_sent_replies_ticket_id_tickets"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sent_replies")),
    )
    op.create_index(op.f("ix_sent_replies_gmail_message_id"), "sent_replies", ["gmail_message_id"])
    op.create_index(op.f("ix_sent_replies_gmail_thread_id"), "sent_replies", ["gmail_thread_id"])
    op.create_index(op.f("ix_sent_replies_sent_at"), "sent_replies", ["sent_at"])
    op.create_index(op.f("ix_sent_replies_sent_by"), "sent_replies", ["sent_by"])
    op.create_index(op.f("ix_sent_replies_ticket_id"), "sent_replies", ["ticket_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_sent_replies_ticket_id"), table_name="sent_replies")
    op.drop_index(op.f("ix_sent_replies_sent_by"), table_name="sent_replies")
    op.drop_index(op.f("ix_sent_replies_sent_at"), table_name="sent_replies")
    op.drop_index(op.f("ix_sent_replies_gmail_thread_id"), table_name="sent_replies")
    op.drop_index(op.f("ix_sent_replies_gmail_message_id"), table_name="sent_replies")
    op.drop_table("sent_replies")
    op.drop_column("emails", "rfc_message_id")
