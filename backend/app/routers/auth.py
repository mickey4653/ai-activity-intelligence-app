"""Authentication routes: OAuth flows for GitHub, Discord, Google."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.connected_account import ConnectedAccount
from app.models.user import User
from app.schemas.auth import AuthorizeResponse, UserResponse
from app.services import github as github_svc
from app.services import discord as discord_svc
from app.services import google as google_svc
from app.utils.security import create_access_token, encrypt_token

router = APIRouter(prefix="/auth", tags=["auth"])

# In-memory state store (use Redis in production)
_oauth_states: set[str] = set()

FRONTEND_URL = "http://localhost:5173"


def _get_frontend_url() -> str:
    if settings.backend_cors_origins:
        return settings.backend_cors_origins[0]
    return FRONTEND_URL


# ─── GitHub OAuth ────────────────────────────────────────────────────────────

@router.get("/github/authorize", response_model=AuthorizeResponse)
async def github_authorize():
    """Generate GitHub OAuth authorization URL."""
    if not settings.github_client_id:
        raise HTTPException(status_code=503, detail="GitHub OAuth not configured")

    state = github_svc.generate_oauth_state()
    _oauth_states.add(state)
    return AuthorizeResponse(authorize_url=github_svc.build_authorize_url(state))


@router.get("/github/callback")
async def github_callback(code: str, state: str, db: AsyncSession = Depends(get_db)):
    """Handle GitHub OAuth callback."""
    if state not in _oauth_states:
        raise HTTPException(status_code=400, detail="Invalid state parameter")
    _oauth_states.discard(state)

    try:
        token_data = await github_svc.exchange_code_for_token(code)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to exchange code: {e}")

    access_token = token_data["access_token"]
    scopes = token_data.get("scope", "").split(",")

    github_user = await github_svc.get_github_user(access_token)
    github_emails = await github_svc.get_github_user_emails(access_token)

    primary_email = next(
        (e["email"] for e in github_emails if e.get("primary")),
        github_user.get("email"),
    )
    if not primary_email:
        raise HTTPException(status_code=400, detail="Could not retrieve email from GitHub")

    user = await _find_or_create_user(db, primary_email, github_user.get("name") or github_user["login"], github_user.get("avatar_url"))
    await _upsert_connected_account(
        db, user.id, "github",
        provider_user_id=str(github_user["id"]),
        provider_username=github_user["login"],
        access_token=access_token,
        scopes=scopes,
    )

    jwt_token = create_access_token(data={"sub": str(user.id)})
    return RedirectResponse(url=f"{_get_frontend_url()}/auth/callback?token={jwt_token}", status_code=302)


# ─── Discord OAuth ───────────────────────────────────────────────────────────

@router.get("/discord/authorize", response_model=AuthorizeResponse)
async def discord_authorize():
    """Generate Discord OAuth authorization URL."""
    if not settings.discord_client_id:
        raise HTTPException(status_code=503, detail="Discord OAuth not configured")

    state = discord_svc.generate_oauth_state()
    _oauth_states.add(state)
    return AuthorizeResponse(authorize_url=discord_svc.build_authorize_url(state))


@router.get("/discord/callback")
async def discord_callback(code: str, state: str, db: AsyncSession = Depends(get_db)):
    """Handle Discord OAuth callback."""
    if state not in _oauth_states:
        raise HTTPException(status_code=400, detail="Invalid state parameter")
    _oauth_states.discard(state)

    try:
        token_data = await discord_svc.exchange_code_for_token(code)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to exchange code: {e}")

    access_token = token_data["access_token"]
    refresh_token = token_data.get("refresh_token")
    scopes = token_data.get("scope", "").split(" ")

    discord_user = await discord_svc.get_discord_user(access_token)

    # Discord email
    email = discord_user.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="Could not retrieve email from Discord. Make sure you granted email access.")

    username = discord_user.get("username", "")
    display_name = discord_user.get("global_name") or username
    avatar_hash = discord_user.get("avatar")
    avatar_url = f"https://cdn.discordapp.com/avatars/{discord_user['id']}/{avatar_hash}.png" if avatar_hash else None

    user = await _find_or_create_user(db, email, display_name, avatar_url)
    await _upsert_connected_account(
        db, user.id, "discord",
        provider_user_id=str(discord_user["id"]),
        provider_username=f"{username}",
        access_token=access_token,
        refresh_token=refresh_token,
        scopes=scopes,
    )

    jwt_token = create_access_token(data={"sub": str(user.id)})
    return RedirectResponse(url=f"{_get_frontend_url()}/auth/callback?token={jwt_token}", status_code=302)


# ─── Google OAuth ────────────────────────────────────────────────────────────

@router.get("/google/authorize", response_model=AuthorizeResponse)
async def google_authorize():
    """Generate Google OAuth authorization URL."""
    if not settings.google_client_id:
        raise HTTPException(status_code=503, detail="Google OAuth not configured")

    state = google_svc.generate_oauth_state()
    _oauth_states.add(state)
    return AuthorizeResponse(authorize_url=google_svc.build_authorize_url(state))


@router.get("/google/callback")
async def google_callback(code: str, state: str, db: AsyncSession = Depends(get_db)):
    """Handle Google OAuth callback."""
    if state not in _oauth_states:
        raise HTTPException(status_code=400, detail="Invalid state parameter")
    _oauth_states.discard(state)

    try:
        token_data = await google_svc.exchange_code_for_token(code)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to exchange code: {e}")

    access_token = token_data["access_token"]
    refresh_token = token_data.get("refresh_token")
    scopes = token_data.get("scope", "").split(" ")

    google_user = await google_svc.get_google_user(access_token)

    email = google_user.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="Could not retrieve email from Google")

    display_name = google_user.get("name", email.split("@")[0])
    avatar_url = google_user.get("picture")

    user = await _find_or_create_user(db, email, display_name, avatar_url)
    await _upsert_connected_account(
        db, user.id, "google",
        provider_user_id=str(google_user.get("id", "")),
        provider_username=email,
        access_token=access_token,
        refresh_token=refresh_token,
        scopes=scopes,
    )

    jwt_token = create_access_token(data={"sub": str(user.id)})
    return RedirectResponse(url=f"{_get_frontend_url()}/auth/callback?token={jwt_token}", status_code=302)


# ─── Current User ────────────────────────────────────────────────────────────

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get the current authenticated user."""
    return current_user


# ─── Helpers ─────────────────────────────────────────────────────────────────

async def _find_or_create_user(
    db: AsyncSession, email: str, display_name: str, avatar_url: str | None
) -> User:
    """Find existing user by email or create a new one."""
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(email=email, display_name=display_name, avatar_url=avatar_url)
        db.add(user)
        await db.flush()
    else:
        # Update avatar if not set
        if not user.avatar_url and avatar_url:
            user.avatar_url = avatar_url

    return user


async def _upsert_connected_account(
    db: AsyncSession,
    user_id,
    provider: str,
    provider_user_id: str,
    provider_username: str,
    access_token: str,
    refresh_token: str | None = None,
    scopes: list[str] | None = None,
) -> ConnectedAccount:
    """Create or update a connected account."""
    result = await db.execute(
        select(ConnectedAccount).where(
            ConnectedAccount.user_id == user_id,
            ConnectedAccount.provider == provider,
        )
    )
    account = result.scalar_one_or_none()

    encrypted_token = encrypt_token(access_token)
    encrypted_refresh = encrypt_token(refresh_token) if refresh_token else None

    if account is None:
        account = ConnectedAccount(
            user_id=user_id,
            provider=provider,
            provider_user_id=provider_user_id,
            provider_username=provider_username,
            access_token_encrypted=encrypted_token,
            refresh_token_encrypted=encrypted_refresh,
            scopes=scopes,
        )
        db.add(account)
    else:
        account.access_token_encrypted = encrypted_token
        account.provider_username = provider_username
        account.scopes = scopes
        if encrypted_refresh:
            account.refresh_token_encrypted = encrypted_refresh

    await db.commit()
    return account
