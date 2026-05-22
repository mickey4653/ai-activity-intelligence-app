"""Discord activity ingestion: fetches guild info and presence data."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import Activity
from app.models.connected_account import ConnectedAccount
from app.services.discord import get_discord_guilds
from app.utils.security import decrypt_token


async def sync_discord_activities(
    db: AsyncSession,
    account: ConnectedAccount,
) -> int:
    """
    Fetch Discord guild membership and store as activity events.
    Discord's API is limited for bots vs user tokens, so we track:
    - Guild memberships (servers the user is in)
    """
    access_token = decrypt_token(account.access_token_encrypted)
    new_count = 0

    # Fetch guilds
    try:
        guilds = await get_discord_guilds(access_token)
    except Exception:
        guilds = []

    for guild in guilds:
        event_data = {
            "guild_id": guild.get("id"),
            "guild_name": guild.get("name", "Unknown"),
            "guild_icon": guild.get("icon"),
            "is_owner": guild.get("owner", False),
            "permissions": guild.get("permissions"),
        }

        source_id = f"discord_guild_{guild.get('id')}"

        stmt = (
            pg_insert(Activity)
            .values(
                account_id=account.id,
                event_type="discord_guild_membership",
                event_data=event_data,
                occurred_at=datetime.now(timezone.utc),
                source_id=source_id,
            )
            .on_conflict_do_nothing(constraint="uq_activity_source")
        )
        result = await db.execute(stmt)
        if result.rowcount > 0:
            new_count += 1

    # Update last_synced_at
    account.last_synced_at = datetime.now(timezone.utc)
    await db.commit()

    return new_count
