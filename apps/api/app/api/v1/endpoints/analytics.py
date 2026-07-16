from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUserDep, SessionDep
from app.schemas.analytics import (
    AnalyticsBucket,
    AnalyticsOverview,
    AnalyticsTimePoint,
    EscalationAnalytics,
    ResponseTimePoint,
)
from app.services.analytics import AnalyticsService

router = APIRouter()


@router.get("/overview", response_model=AnalyticsOverview)
async def analytics_overview(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> AnalyticsOverview:
    return await AnalyticsService(session).overview(_require_workspace_id(current_user))


@router.get("/volume", response_model=list[AnalyticsTimePoint])
async def email_volume(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> list[AnalyticsTimePoint]:
    return await AnalyticsService(session).email_volume(_require_workspace_id(current_user))


@router.get("/intents", response_model=list[AnalyticsBucket])
async def intent_distribution(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> list[AnalyticsBucket]:
    return await AnalyticsService(session).intent_distribution(_require_workspace_id(current_user))


@router.get("/sentiment", response_model=list[AnalyticsBucket])
async def sentiment_distribution(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> list[AnalyticsBucket]:
    workspace_id = _require_workspace_id(current_user)
    return await AnalyticsService(session).sentiment_distribution(workspace_id)


@router.get("/status", response_model=list[AnalyticsBucket])
async def status_distribution(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> list[AnalyticsBucket]:
    return await AnalyticsService(session).status_distribution(_require_workspace_id(current_user))


@router.get("/urgency", response_model=list[AnalyticsBucket])
async def urgency_distribution(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> list[AnalyticsBucket]:
    return await AnalyticsService(session).urgency_distribution(_require_workspace_id(current_user))


@router.get("/response-time", response_model=list[ResponseTimePoint])
async def response_time_trend(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> list[ResponseTimePoint]:
    return await AnalyticsService(session).response_time_trend(_require_workspace_id(current_user))


@router.get("/escalations", response_model=EscalationAnalytics)
async def escalation_analytics(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> EscalationAnalytics:
    return await AnalyticsService(session).escalations(_require_workspace_id(current_user))


def _require_workspace_id(current_user: CurrentUserDep) -> UUID:
    if current_user.workspace_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Create a workspace before viewing analytics.",
        )
    return current_user.workspace_id
