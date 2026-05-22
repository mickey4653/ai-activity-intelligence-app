"""Activity ingestion service: fetches and stores GitHub events."""

from datetime import datetime, timezone
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import Activity
from app.models.connected_account import ConnectedAccount
from app.utils.security import decrypt_token

GITHUB_API_BASE = "https://api.github.com"


async def sync_github_activities(
    db: AsyncSession,
    account: ConnectedAccount,
    max_pages: int = 3,
) -> int:
    """
    Fetch recent GitHub events for a connected account and store them.
    Returns the number of new activities ingested.
    """
    access_token = decrypt_token(account.access_token_encrypted)
    username = account.provider_username

    events = await _fetch_github_events(access_token, username, max_pages)
    new_count = 0

    for event in events:
        activity = _normalize_github_event(event, account.id)
        if activity is None:
            continue

        # Upsert: skip if source_id already exists for this account
        stmt = (
            pg_insert(Activity)
            .values(
                account_id=activity["account_id"],
                event_type=activity["event_type"],
                event_data=activity["event_data"],
                occurred_at=activity["occurred_at"],
                source_id=activity["source_id"],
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


async def _fetch_github_events(
    access_token: str, username: str, max_pages: int
) -> list[dict]:
    """Fetch user events from GitHub API with pagination."""
    all_events = []

    async with httpx.AsyncClient(timeout=15.0) as client:
        for page in range(1, max_pages + 1):
            response = await client.get(
                f"{GITHUB_API_BASE}/users/{username}/events",
                params={"per_page": 30, "page": page},
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github+json",
                },
            )

            # Handle rate limiting
            if response.status_code == 403:
                remaining = response.headers.get("x-ratelimit-remaining", "0")
                if remaining == "0":
                    raise RuntimeError(
                        "GitHub API rate limit exceeded. Please wait before syncing again."
                    )

            if response.status_code == 401:
                raise RuntimeError(
                    "GitHub token is invalid or expired. Please reconnect your account."
                )

            if response.status_code != 200:
                break

            page_events = response.json()
            if not page_events:
                break

            all_events.extend(page_events)

    return all_events


def _normalize_github_event(event: dict, account_id: UUID) -> dict | None:
    """
    Normalize a GitHub event into our activity schema.
    Returns None for event types we don't track.
    """
    event_type_map = {
        "PushEvent": "push",
        "PullRequestEvent": "pull_request",
        "IssuesEvent": "issue",
        "IssueCommentEvent": "issue_comment",
        "CreateEvent": "create_branch_tag",
        "DeleteEvent": "delete_branch_tag",
        "WatchEvent": "star",
        "ForkEvent": "fork",
        "PullRequestReviewEvent": "pr_review",
        "PullRequestReviewCommentEvent": "pr_review_comment",
        "ReleaseEvent": "release",
    }

    gh_type = event.get("type")
    if gh_type not in event_type_map:
        return None

    event_type = event_type_map[gh_type]
    payload = event.get("payload", {})
    repo = event.get("repo", {})
    created_at = event.get("created_at")

    # Build a clean event_data payload
    event_data = {
        "github_event_id": event.get("id"),
        "github_type": gh_type,
        "repo_name": repo.get("name", ""),
        "repo_url": f"https://github.com/{repo.get('name', '')}",
    }

    # Add type-specific data
    if gh_type == "PushEvent":
        commits = payload.get("commits", [])
        event_data["commit_count"] = len(commits)
        event_data["commits"] = [
            {"sha": c.get("sha", "")[:7], "message": c.get("message", "")[:100]}
            for c in commits[:5]  # Limit stored commits
        ]
        event_data["ref"] = payload.get("ref", "")

    elif gh_type == "PullRequestEvent":
        pr = payload.get("pull_request", {})
        event_data["action"] = payload.get("action", "")
        event_data["pr_number"] = pr.get("number")
        event_data["pr_title"] = pr.get("title", "")[:200]
        event_data["pr_state"] = pr.get("state", "")
        event_data["pr_url"] = pr.get("html_url", "")

    elif gh_type == "IssuesEvent":
        issue = payload.get("issue", {})
        event_data["action"] = payload.get("action", "")
        event_data["issue_number"] = issue.get("number")
        event_data["issue_title"] = issue.get("title", "")[:200]
        event_data["issue_url"] = issue.get("html_url", "")

    elif gh_type == "IssueCommentEvent":
        event_data["action"] = payload.get("action", "")
        event_data["comment_body"] = payload.get("comment", {}).get("body", "")[:300]
        event_data["issue_number"] = payload.get("issue", {}).get("number")

    elif gh_type == "CreateEvent":
        event_data["ref_type"] = payload.get("ref_type", "")
        event_data["ref"] = payload.get("ref", "")

    elif gh_type == "PullRequestReviewEvent":
        event_data["action"] = payload.get("action", "")
        event_data["review_state"] = payload.get("review", {}).get("state", "")
        event_data["pr_number"] = payload.get("pull_request", {}).get("number")

    return {
        "account_id": account_id,
        "event_type": event_type,
        "event_data": event_data,
        "occurred_at": datetime.fromisoformat(created_at.replace("Z", "+00:00")) if created_at else datetime.now(timezone.utc),
        "source_id": event.get("id"),
    }


async def get_recent_activities(
    db: AsyncSession,
    account_id: UUID,
    limit: int = 50,
) -> list[Activity]:
    """Get recent activities for an account, ordered by time."""
    result = await db.execute(
        select(Activity)
        .where(Activity.account_id == account_id)
        .order_by(Activity.occurred_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())
