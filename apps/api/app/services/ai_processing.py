from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.ai_draft import AiDraft
from app.models.email import Email
from app.models.ticket import Ticket, TicketStatus
from app.models.workspace import Workspace
from app.schemas.ai import AiProcessResponse
from app.schemas.ticket import TicketWithEmailResponse
from app.services.gemini import GeminiService
from app.services.knowledge import KnowledgeService


class TicketProcessingError(Exception):
    """Raised when a ticket cannot be processed by AI."""


@dataclass(slots=True)
class AiProcessingService:
    session: AsyncSession
    settings: Settings

    async def process_ticket(self, *, workspace_id: UUID, ticket_id: UUID) -> AiProcessResponse:
        ticket, email, workspace = await self._load_ticket_context(
            workspace_id=workspace_id,
            ticket_id=ticket_id,
        )

        body_text = email.body_text or email.snippet or ""
        if not body_text.strip():
            raise TicketProcessingError("Ticket email does not contain readable text.")

        knowledge_chunks = await KnowledgeService(self.session, self.settings).search(
            workspace_id=workspace_id,
            query=f"{email.subject}\n\n{body_text[:2000]}",
            limit=5,
        )
        analysis = await GeminiService(self.settings).analyze_support_email(
            company_name=workspace.company_name,
            brand_tone=workspace.brand_tone,
            support_signature=workspace.support_signature,
            default_language=workspace.default_language,
            subject=email.subject,
            sender_email=email.sender_email,
            body_text=body_text,
            knowledge_context=[chunk.chunk_text for chunk in knowledge_chunks],
        )

        ticket.ai_summary = analysis.summary
        ticket.intent = analysis.primary_intent
        ticket.secondary_intent = analysis.secondary_intent
        ticket.sentiment = analysis.sentiment
        ticket.urgency = analysis.urgency
        ticket.confidence_score = analysis.confidence_score
        ticket.escalation_required = analysis.escalation_required
        ticket.escalation_reason = analysis.escalation_reason
        ticket.internal_note = analysis.internal_note
        ticket.status = (
            TicketStatus.ESCALATED.value
            if analysis.escalation_required
            else TicketStatus.DRAFT_READY.value
        )

        draft = AiDraft(
            ticket_id=ticket.id,
            draft_body=analysis.draft_reply,
            tone=workspace.brand_tone,
            confidence_score=analysis.confidence_score,
            model_used=self.settings.gemini_analysis_model,
            sources_used=[
                {
                    "document_id": str(chunk.document_id),
                    "document_title": chunk.document_title,
                    "chunk_id": str(chunk.id),
                    "similarity": f"{chunk.similarity:.4f}",
                }
                for chunk in knowledge_chunks
            ],
        )
        self.session.add(draft)
        await self.session.commit()
        await self.session.refresh(ticket)
        await self.session.refresh(draft)

        return AiProcessResponse(
            ticket=_ticket_with_email_response(ticket, email),
            draft=draft,
        )

    async def _load_ticket_context(
        self,
        *,
        workspace_id: UUID,
        ticket_id: UUID,
    ) -> tuple[Ticket, Email, Workspace]:
        result = await self.session.execute(
            select(Ticket, Email, Workspace)
            .join(Email, Ticket.email_id == Email.id)
            .join(Workspace, Ticket.workspace_id == Workspace.id)
            .where(Ticket.workspace_id == workspace_id, Ticket.id == ticket_id)
        )
        row = result.one_or_none()
        if row is None:
            raise TicketProcessingError("Ticket not found.")
        ticket, email, workspace = row
        return ticket, email, workspace


def _ticket_with_email_response(ticket: Ticket, email: Email) -> TicketWithEmailResponse:
    return TicketWithEmailResponse(
        id=ticket.id,
        workspace_id=ticket.workspace_id,
        email_id=ticket.email_id,
        customer_email=ticket.customer_email,
        status=ticket.status,
        intent=ticket.intent,
        secondary_intent=ticket.secondary_intent,
        sentiment=ticket.sentiment,
        urgency=ticket.urgency,
        confidence_score=ticket.confidence_score,
        escalation_required=ticket.escalation_required,
        escalation_reason=ticket.escalation_reason,
        assigned_to=ticket.assigned_to,
        ai_summary=ticket.ai_summary,
        internal_note=ticket.internal_note,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        subject=email.subject,
        sender_name=email.sender_name,
        sender_email=email.sender_email,
        snippet=email.snippet,
        body_text=email.body_text,
        received_at=email.received_at,
    )
