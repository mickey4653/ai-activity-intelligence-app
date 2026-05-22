"""Google activity ingestion: fetches calendar events."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import Activity
from app.models.connected_account import ConnectedAccount
from app.services.google import get_calendar_events
from app.utils.security import decrypt_token


async def sync_google_activities(
    db: AsyncSession,
    account: ConnectedAccount,
) -> int:
    """
    Fetch Google Calendar events and store as activity events.
    Tracks meetings, focus time, and scheduling patterns.
    """
    access_token = decrypt_token(account.access_token_encrypted)
    new_count = 0

    try:
        events = await get_calendar_events(access_token, max_results=100)
    except Exception:
        events = []

    for event in events:
        event_id = event.get("id", "")
        start = event.get("start", {})
        end = event.get("end", {})

        # Parse start time
        start_time_str = start.get("dateTime") or start.get("date")
        if not start_time_str:
            continue

        try:
            if "T" in start_time_str:
                occurred_at = datetime.fromisoformat(start_time_str)
            else:
                occurred_at = datetime.strptime(start_time_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            continue

        # Determine event type
        attendees = event.get("attendees", [])
        is_meeting = len(attendees) > 1
        event_type = "google_meeting" if is_meeting else "google_calendar_event"

        event_data = {
            "calendar_event_id": event_id,
            "summary": event.get("summary", "No title")[:200],
            "description": (event.get("description") or "")[:300],
            "start_time": start_time_str,
            "end_time": end.get("dateTime") or end.get("date"),
            "attendee_count": len(attendees),
            "status": event.get("status", "confirmed"),
            "is_meeting": is_meeting,
            "organizer": event.get("organizer", {}).get("email", ""),
            "html_link": event.get("htmlLink", ""),
        }

        source_id = f"google_cal_{event_id}"

        stmt = (
            pg_insert(Activity)
            .values(
                account_id=account.id,
                event_type=event_type,
                event_data=event_data,
                occurred_at=occurred_at,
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
