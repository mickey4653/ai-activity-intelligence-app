"""Activity routes: sync and retrieve activity data."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.activity import Activity
from app.models.connected_account import ConnectedAccount
from app.models.user import User
from app.schemas.activity import ActivityResponse, SyncResponse
from app.services.ingestion import sync_github_activities
from app.services.ingestion_discord import sync_discord_activities
from app.services.ingestion_google import sync_google_activities

router = APIRouter(prefix="/activities", tags=["activities"])


@router.post("/sync/github", response_model=SyncResponse)
async def sync_github(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger a sync of GitHub activities for the current user."""
    account = await _get_account(db, current_user.id, "github")
    try:
        new_count = await sync_github_activities(db, account)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"GitHub sync failed: {e}")

    return SyncResponse(new_activities=new_count, message=f"Synced {new_count} new activities from GitHub.")


@router.post("/sync/discord", response_model=SyncResponse)
async def sync_discord(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger a sync of Discord activities for the current user."""
    account = await _get_account(db, current_user.id, "discord")
    try:
        new_count = await sync_discord_activities(db, account)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Discord sync failed: {e}")

    return SyncResponse(new_activities=new_count, message=f"Synced {new_count} new activities from Discord.")


@router.post("/sync/google", response_model=SyncResponse)
async def sync_google(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger a sync of Google Calendar activities for the current user."""
    account = await _get_account(db, current_user.id, "google")
    try:
        new_count = await sync_google_activities(db, account)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Google sync failed: {e}")

    return SyncResponse(new_activities=new_count, message=f"Synced {new_count} new activities from Google Calendar.")


@router.post("/sync/all", response_model=SyncResponse)
async def sync_all(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Sync all connected accounts."""
    result = await db.execute(
        select(ConnectedAccount).where(ConnectedAccount.user_id == current_user.id)
    )
    accounts = result.scalars().all()

    total_new = 0
    providers_synced = []

    for account in accounts:
        try:
            if account.provider == "github":
                count = await sync_github_activities(db, account)
            elif account.provider == "discord":
                count = await sync_discord_activities(db, account)
            elif account.provider == "google":
                count = await sync_google_activities(db, account)
            else:
                continue
            total_new += count
            providers_synced.append(account.provider)
        except Exception:
            continue  # Skip failed providers, sync the rest

    return SyncResponse(
        new_activities=total_new,
        message=f"Synced {total_new} new activities from {', '.join(providers_synced) or 'no providers'}.",
    )


@router.get("/", response_model=list[ActivityResponse])
async def list_activities(
    limit: int = Query(default=50, le=200),
    event_type: str | None = Query(default=None),
    provider: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List activities for the current user across all connected accounts."""
    # Get account IDs, optionally filtered by provider
    accounts_query = select(ConnectedAccount.id).where(ConnectedAccount.user_id == current_user.id)
    if provider:
        accounts_query = accounts_query.where(ConnectedAccount.provider == provider)

    accounts_result = await db.execute(accounts_query)
    account_ids = [row[0] for row in accounts_result.all()]

    if not account_ids:
        return []

    query = (
        select(Activity)
        .where(Activity.account_id.in_(account_ids))
        .order_by(Activity.occurred_at.desc())
        .limit(limit)
    )

    if event_type:
        query = query.where(Activity.event_type == event_type)

    result = await db.execute(query)
    return list(result.scalars().all())


async def _get_account(db: AsyncSession, user_id, provider: str) -> ConnectedAccount:
    """Get a connected account or raise 404."""
    result = await db.execute(
        select(ConnectedAccount).where(
            ConnectedAccount.user_id == user_id,
            ConnectedAccount.provider == provider,
        )
    )
    account = result.scalar_one_or_none()
    if account is None:
        raise HTTPException(
            status_code=404,
            detail=f"No {provider} account connected. Connect {provider} first.",
        )
    return account
