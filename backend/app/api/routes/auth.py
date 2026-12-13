import secrets
from typing import Optional
from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.dependencies import get_auth_service, get_current_user, get_oauth_provider, get_profile_service
from app.core.config import settings
from app.core.security import TokenManager, verify_turnstile_token
from app.database.models.models import User
from app.schemas.auth_schemas import (
    AuthTokenResponse,
    ForgotPasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    SignupRequest,
    VerifyEmailRequest,
)
from app.services.auth_service import AuthError, IAuthService, IOAuthProvider
from app.services.profile_service import IProfileService

router = APIRouter(prefix="/auth", tags=["Authentication"])
_bearer_optional = HTTPBearer(auto_error=False)
_tokens = TokenManager()
_REFRESH_COOKIE = "prism_refresh_token"


def _extract_client_ip(request: Request) -> Optional[str]:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first_hop = forwarded.split(",")[0].strip()
        if first_hop:
            return first_hop
    return request.client.host if request.client else None


def _set_refresh_cookie(response: Response, raw_token: Optional[str]) -> None:
    if not raw_token:
        return
    cookie_kwargs = {
        "key": _REFRESH_COOKIE,
        "value": raw_token,
        "httponly": True,
        "secure": (settings.ENVIRONMENT.lower() == "production"),
        "samesite": settings.COOKIE_SAMESITE,
        "max_age": settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    }
    if settings.COOKIE_DOMAIN:
        cookie_kwargs["domain"] = settings.COOKIE_DOMAIN
    response.set_cookie(**cookie_kwargs)


@router.post("/signup", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    data: SignupRequest,
    request: Request,
    response: Response,
    auth_service: IAuthService = Depends(get_auth_service),
):
    """Create a new user account with Argon2id hashing and JWT + HttpOnly refresh token."""
    client_ip = _extract_client_ip(request)
    if not await verify_turnstile_token(data.turnstile_token, remote_ip=client_ip, expected_action="signup"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Human verification failed.")
    try:
        res = await auth_service.signup(data)
    except AuthError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)
    _set_refresh_cookie(response, res.refresh_token)
    return res


@router.post("/login", response_model=AuthTokenResponse)
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    auth_service: IAuthService = Depends(get_auth_service),
):
    """Authenticate user with rate-limiting/lockout and issue JWT + rotating refresh token."""
    client_ip = _extract_client_ip(request)
    if not await verify_turnstile_token(data.turnstile_token, remote_ip=client_ip, expected_action="login"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Human verification failed.")
    try:
        res = await auth_service.login(data)
    except AuthError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)
    _set_refresh_cookie(response, res.refresh_token)
    return res


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh_session(
    response: Response,
    body: Optional[RefreshTokenRequest] = None,
    prism_refresh_token: Optional[str] = Cookie(default=None),
    auth_service: IAuthService = Depends(get_auth_service),
):
    """Rotate refresh token (accepts explicit request body or HttpOnly cookie)."""
    raw_token = (body.refresh_token if body and body.refresh_token else None) or prism_refresh_token
    try:
        res = await auth_service.refresh_session(raw_token or "")
    except AuthError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)
    _set_refresh_cookie(response, res.refresh_token)
    return res


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    all_sessions: bool = Query(default=False),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_optional),
    prism_refresh_token: Optional[str] = Cookie(default=None),
    auth_service: IAuthService = Depends(get_auth_service),
):
    """Revoke access token JTI in cache and invalidate refresh token(s)."""
    jti = None
    user_id = None
    if credentials:
        try:
            payload = _tokens.decode_access_token(credentials.credentials)
            jti = payload.get("jti")
            user_id = str(payload.get("sub"))
        except Exception:
            pass
    await auth_service.logout(jti, prism_refresh_token, all_sessions=all_sessions, user_id=user_id)
    if settings.COOKIE_DOMAIN:
        response.delete_cookie(_REFRESH_COOKIE, domain=settings.COOKIE_DOMAIN)
    else:
        response.delete_cookie(_REFRESH_COOKIE)


@router.post("/verify-email", status_code=status.HTTP_200_OK)
async def verify_email(
    data: VerifyEmailRequest,
    auth_service: IAuthService = Depends(get_auth_service),
):
    try:
        await auth_service.verify_email(data.token)
    except AuthError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)
    return {"message": "Email verified successfully."}


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
async def forgot_password(
    data: ForgotPasswordRequest,
    auth_service: IAuthService = Depends(get_auth_service),
):
    await auth_service.request_password_reset(data.email)
    return {"message": "If an account exists for that email, a password reset link has been sent."}


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(
    data: ResetPasswordRequest,
    auth_service: IAuthService = Depends(get_auth_service),
):
    try:
        await auth_service.reset_password(data.token, data.new_password)
    except AuthError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)
    return {"message": "Password updated successfully."}


@router.get("/oauth/{provider}")
async def oauth_authorize(
    provider: str,
    redirect_uri: str = Query(default="http://localhost:3000/auth/callback"),
    oauth_provider: IOAuthProvider = Depends(get_oauth_provider),
):
    try:
        url = oauth_provider.get_authorization_url(provider, state=secrets.token_urlsafe(16), redirect_uri=redirect_uri)
        return {"authorization_url": url}
    except AuthError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.get("/oauth/{provider}/callback", response_model=AuthTokenResponse)
async def oauth_callback(
    provider: str,
    code: str,
    response: Response,
    redirect_uri: str = Query(default="http://localhost:3000/auth/callback"),
    oauth_provider: IOAuthProvider = Depends(get_oauth_provider),
    auth_service: IAuthService = Depends(get_auth_service),
):
    try:
        info = await oauth_provider.exchange_code(provider, code, redirect_uri)
        res = await auth_service.oauth_login(
            provider=provider,
            provider_user_id=info["provider_user_id"],
            email=info["email"],
            name=info.get("name"),
        )
    except AuthError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)
    _set_refresh_cookie(response, res.refresh_token)
    return res


@router.get("/me")
async def get_me(
    current_user: User = Depends(get_current_user),
    profile_service: IProfileService = Depends(get_profile_service),
):
    """Return authenticated user summary paired with background profile in one round-trip."""
    profile = await profile_service.get_profile(current_user.id)
    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
        "affiliation": current_user.affiliation,
        "primary_field": current_user.primary_field,
        "email_verified": bool(current_user.email_verified),
        "onboarding_completed": bool(profile.onboarding_completed),
        "profile": profile.model_dump(),
    }
