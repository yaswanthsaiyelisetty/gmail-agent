from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import RedirectResponse

from app.api.deps import CurrentUserDep, SessionDep, SettingsDep
from app.schemas.gmail import GmailConnectResponse, GmailStatusResponse
from app.schemas.sync import GmailSyncRequest, GmailSyncResponse
from app.services.gmail import (
    GmailOAuthExchangeError,
    GmailOAuthService,
    InvalidOAuthStateError,
    MissingGoogleOAuthSettingsError,
    UserWorkspaceRequiredError,
    build_gmail_redirect_url,
)
from app.services.gmail_sync import GmailNotConnectedError, GmailSyncService, GmailTokenRefreshError

router = APIRouter()


@router.get("/connect", response_model=GmailConnectResponse)
async def connect_gmail(
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> GmailConnectResponse:
    service = GmailOAuthService(session=session, settings=settings)
    try:
        return service.build_authorization_url(current_user)
    except UserWorkspaceRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Create a workspace before connecting Gmail.",
        ) from exc
    except MissingGoogleOAuthSettingsError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth credentials are not configured.",
        ) from exc


@router.get("/callback")
async def gmail_callback(
    session: SessionDep,
    settings: SettingsDep,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
) -> RedirectResponse:
    if error is not None:
        return RedirectResponse(build_gmail_redirect_url(settings, status="oauth_denied"))

    if not code or not state:
        return RedirectResponse(build_gmail_redirect_url(settings, status="missing_callback_data"))

    service = GmailOAuthService(session=session, settings=settings)
    try:
        await service.complete_callback(code=code, state=state)
    except (
        GmailOAuthExchangeError,
        InvalidOAuthStateError,
        MissingGoogleOAuthSettingsError,
    ):
        return RedirectResponse(build_gmail_redirect_url(settings, status="connection_failed"))

    return RedirectResponse(build_gmail_redirect_url(settings, status="connected"))


@router.get("/status", response_model=GmailStatusResponse)
async def gmail_status(
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> GmailStatusResponse:
    return await GmailOAuthService(session=session, settings=settings).get_status(current_user)


@router.post("/sync", response_model=GmailSyncResponse)
async def sync_gmail(
    payload: GmailSyncRequest,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> GmailSyncResponse:
    service = GmailSyncService(session=session, settings=settings)
    try:
        return await service.sync_recent_messages(
            user=current_user,
            max_results=payload.max_results,
            query=payload.query,
        )
    except GmailNotConnectedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Connect Gmail before syncing messages.",
        ) from exc
    except GmailTokenRefreshError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Gmail token refresh failed. Reconnect Gmail and try again.",
        ) from exc


@router.delete("/disconnect", response_model=GmailStatusResponse)
async def disconnect_gmail(
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> GmailStatusResponse:
    return await GmailOAuthService(session=session, settings=settings).disconnect(current_user)
