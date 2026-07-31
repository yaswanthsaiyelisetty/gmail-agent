from fastapi import APIRouter, HTTPException, Request, status

from app.api.deps import CurrentUserDep, SessionDep, SettingsDep
from app.schemas.auth import (
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetRequestResponse,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.services.auth import (
    AuthService,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidPasswordResetTokenError,
)

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserCreate,
    session: SessionDep,
    settings: SettingsDep,
) -> UserResponse:
    service = AuthService(session=session, settings=settings)
    try:
        user = await service.register_user(payload)
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        ) from exc
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: UserLogin,
    session: SessionDep,
    settings: SettingsDep,
) -> TokenResponse:
    service = AuthService(session=session, settings=settings)
    try:
        user = await service.authenticate_user(email=payload.email, password=payload.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    token, expires_in = service.create_user_access_token(user)
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post("/forgot-password", response_model=PasswordResetRequestResponse)
async def forgot_password(
    payload: PasswordResetRequest,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
) -> PasswordResetRequestResponse:
    service = AuthService(session=session, settings=settings)
    message, reset_url = await service.request_password_reset(
        payload,
        request_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    return PasswordResetRequestResponse(message=message, reset_url=reset_url)


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    payload: PasswordResetConfirm,
    session: SessionDep,
    settings: SettingsDep,
) -> MessageResponse:
    service = AuthService(session=session, settings=settings)
    try:
        await service.confirm_password_reset(payload)
    except InvalidPasswordResetTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid or has expired.",
        ) from exc
    return MessageResponse(message="Password reset successfully. You can now log in.")


@router.post("/logout", response_model=MessageResponse)
async def logout() -> MessageResponse:
    return MessageResponse(message="Logged out. Please remove the access token on the client.")


@router.get("/me", response_model=UserResponse)
async def me(current_user: CurrentUserDep) -> UserResponse:
    return UserResponse.model_validate(current_user)
