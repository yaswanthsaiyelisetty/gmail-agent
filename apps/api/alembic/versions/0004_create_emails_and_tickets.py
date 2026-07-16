"""Create emails and tickets.

Revision ID: 0004_create_emails_and_tickets
Revises: 0003_create_gmail_connections
Create Date: 2026-07-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0004_create_emails_and_tickets"
down_revision = "0003_create_gmail_connections"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "emails",
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("gmail_connection_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("gmail_message_id", sa.String(length=128), nullable=False),
        sa.Column("gmail_thread_id", sa.String(length=128), nullable=False),
        sa.Column("sender_name", sa.String(length=320), nullable=True),
        sa.Column("sender_email", sa.String(length=320), nullable=False),
        sa.Column("subject", sa.String(length=1000), nullable=False),
        sa.Column("snippet", sa.Text(), nullable=True),
        sa.Column("body_text", sa.Text(), nullable=True),
        sa.Column("body_html", sa.Text(), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column("has_attachments", sa.Boolean(), nullable=False),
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
            ["gmail_connection_id"],
            ["gmail_connections.id"],
            name=op.f("fk_emails_gmail_connection_id_gmail_connections"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_emails_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_emails")),
    )
    op.create_index(op.f("ix_emails_gmail_connection_id"), "emails", ["gmail_connection_id"])
    op.create_index(op.f("ix_emails_gmail_message_id"), "emails", ["gmail_message_id"], unique=True)
    op.create_index(op.f("ix_emails_gmail_thread_id"), "emails", ["gmail_thread_id"])
    op.create_index(op.f("ix_emails_received_at"), "emails", ["received_at"])
    op.create_index(op.f("ix_emails_sender_email"), "emails", ["sender_email"])
    op.create_index(op.f("ix_emails_workspace_id"), "emails", ["workspace_id"])

    op.create_table(
        "tickets",
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("customer_email", sa.String(length=320), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("intent", sa.String(length=80), nullable=True),
        sa.Column("secondary_intent", sa.String(length=80), nullable=True),
        sa.Column("sentiment", sa.String(length=40), nullable=True),
        sa.Column("urgency", sa.String(length=40), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("escalation_required", sa.Boolean(), nullable=False),
        sa.Column("escalation_reason", sa.Text(), nullable=True),
        sa.Column("assigned_to", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("ai_summary", sa.Text(), nullable=True),
        sa.Column("internal_note", sa.Text(), nullable=True),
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
            ["assigned_to"],
            ["users.id"],
            name=op.f("fk_tickets_assigned_to_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["email_id"],
            ["emails.id"],
            name=op.f("fk_tickets_email_id_emails"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_tickets_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tickets")),
        sa.UniqueConstraint("email_id", name=op.f("uq_tickets_email_id")),
    )
    op.create_index(op.f("ix_tickets_assigned_to"), "tickets", ["assigned_to"])
    op.create_index(op.f("ix_tickets_customer_email"), "tickets", ["customer_email"])
    op.create_index(op.f("ix_tickets_email_id"), "tickets", ["email_id"], unique=True)
    op.create_index(op.f("ix_tickets_workspace_id"), "tickets", ["workspace_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_tickets_workspace_id"), table_name="tickets")
    op.drop_index(op.f("ix_tickets_email_id"), table_name="tickets")
    op.drop_index(op.f("ix_tickets_customer_email"), table_name="tickets")
    op.drop_index(op.f("ix_tickets_assigned_to"), table_name="tickets")
    op.drop_table("tickets")

    op.drop_index(op.f("ix_emails_workspace_id"), table_name="emails")
    op.drop_index(op.f("ix_emails_sender_email"), table_name="emails")
    op.drop_index(op.f("ix_emails_received_at"), table_name="emails")
    op.drop_index(op.f("ix_emails_gmail_thread_id"), table_name="emails")
    op.drop_index(op.f("ix_emails_gmail_message_id"), table_name="emails")
    op.drop_index(op.f("ix_emails_gmail_connection_id"), table_name="emails")
    op.drop_table("emails")
