"""AI service: OpenAI-powered activity analysis, summaries, and anomaly detection."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from openai import AsyncOpenAI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.activity import Activity
from app.models.connected_account import ConnectedAccount
from app.models.insight import Insight

_client: AsyncOpenAI | None = None


def get_openai_client() -> AsyncOpenAI:
    """Lazy-initialize the OpenAI async client."""
    global _client
    if _client is None:
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY not configured")
        _client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _client


async def generate_daily_summary(
    db: AsyncSession,
    user_id: UUID,
) -> Insight:
    """Generate an AI-powered daily activity summary for a user."""
    # Fetch last 24h of activities
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    activities = await _get_user_activities(db, user_id, since)

    if not activities:
        # Store a simple insight even with no data
        insight = Insight(
            user_id=user_id,
            insight_type="daily_summary",
            content="No activity recorded in the last 24 hours. Take a break or sync your accounts!",
            metadata_={"activity_count": 0},
            period_start=since,
            period_end=datetime.now(timezone.utc),
        )
        db.add(insight)
        await db.commit()
        await db.refresh(insight)
        return insight

    # Build context for the AI
    activity_text = _format_activities_for_prompt(activities)

    prompt = f"""You are an AI productivity analyst. Analyze the following developer activity from the last 24 hours and provide a concise, insightful summary.

Activity Data:
{activity_text}

Provide:
1. A brief overview of what was accomplished (2-3 sentences)
2. Key highlights (most significant work)
3. Productivity patterns you notice (e.g., burst coding, steady pace, focus areas)
4. One actionable suggestion for improvement

Keep the tone professional but friendly. Be specific about repos and work done. Format with markdown."""

    client = get_openai_client()
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a developer productivity analyst. Be concise and data-driven."},
            {"role": "user", "content": prompt},
        ],
        max_tokens=500,
        temperature=0.7,
    )

    summary_content = response.choices[0].message.content or "Unable to generate summary."

    insight = Insight(
        user_id=user_id,
        insight_type="daily_summary",
        content=summary_content,
        metadata_={
            "activity_count": len(activities),
            "model": "gpt-4o-mini",
            "period_hours": 24,
        },
        period_start=since,
        period_end=datetime.now(timezone.utc),
    )
    db.add(insight)
    await db.commit()
    await db.refresh(insight)
    return insight


async def generate_weekly_summary(
    db: AsyncSession,
    user_id: UUID,
) -> Insight:
    """Generate an AI-powered weekly activity summary."""
    since = datetime.now(timezone.utc) - timedelta(days=7)
    activities = await _get_user_activities(db, user_id, since)

    if not activities:
        insight = Insight(
            user_id=user_id,
            insight_type="weekly_summary",
            content="No activity recorded this week. Connect your accounts and sync to get started!",
            metadata_={"activity_count": 0},
            period_start=since,
            period_end=datetime.now(timezone.utc),
        )
        db.add(insight)
        await db.commit()
        await db.refresh(insight)
        return insight

    activity_text = _format_activities_for_prompt(activities)

    # Compute basic stats for context
    event_types = {}
    repos = set()
    for a in activities:
        event_types[a.event_type] = event_types.get(a.event_type, 0) + 1
        repo = a.event_data.get("repo_name", "")
        if repo:
            repos.add(repo)

    stats_text = f"""
Stats: {len(activities)} total events across {len(repos)} repositories.
Event breakdown: {', '.join(f'{k}: {v}' for k, v in sorted(event_types.items(), key=lambda x: -x[1]))}
Repos: {', '.join(list(repos)[:10])}"""

    prompt = f"""You are an AI productivity analyst. Analyze this developer's weekly activity and provide a comprehensive weekly report.

{stats_text}

Recent Activity Sample (last 50 events):
{activity_text}

Provide:
1. Weekly overview (what was the main focus this week?)
2. Productivity score estimate (1-10) with justification
3. Top accomplishments
4. Work patterns (active days/times, burst vs steady work)
5. Recommendations for next week

Format with markdown. Be specific and data-driven."""

    client = get_openai_client()
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a developer productivity analyst providing weekly reports."},
            {"role": "user", "content": prompt},
        ],
        max_tokens=800,
        temperature=0.7,
    )

    content = response.choices[0].message.content or "Unable to generate weekly summary."

    insight = Insight(
        user_id=user_id,
        insight_type="weekly_summary",
        content=content,
        metadata_={
            "activity_count": len(activities),
            "repos": list(repos)[:10],
            "model": "gpt-4o-mini",
            "period_days": 7,
        },
        period_start=since,
        period_end=datetime.now(timezone.utc),
    )
    db.add(insight)
    await db.commit()
    await db.refresh(insight)
    return insight


async def detect_anomalies(
    db: AsyncSession,
    user_id: UUID,
) -> Insight | None:
    """Detect unusual activity patterns and generate an anomaly report."""
    # Event types that are static snapshots, not real-time activity
    EXCLUDED_EVENT_TYPES = {"discord_guild_membership"}

    # Compare last 24h to the previous 7-day average
    now = datetime.now(timezone.utc)
    last_24h = now - timedelta(hours=24)
    last_week = now - timedelta(days=7)

    recent_activities = [
        a for a in await _get_user_activities(db, user_id, last_24h)
        if a.event_type not in EXCLUDED_EVENT_TYPES
    ]
    week_activities = [
        a for a in await _get_user_activities(db, user_id, last_week)
        if a.event_type not in EXCLUDED_EVENT_TYPES
    ]

    recent_count = len(recent_activities)
    # Average daily count over the week (excluding today)
    week_count = len(week_activities) - recent_count
    avg_daily = week_count / 6 if week_count > 0 else 0

    anomalies = []

    # Check for activity volume anomaly
    if avg_daily > 0 and recent_count > avg_daily * 2.5:
        anomalies.append(f"Unusually high activity: {recent_count} events today vs {avg_daily:.0f} daily average")
    elif avg_daily > 5 and recent_count < avg_daily * 0.2:
        anomalies.append(f"Unusually low activity: {recent_count} events today vs {avg_daily:.0f} daily average")

    # Check for unusual hours (activity between midnight and 5am)
    late_night = [a for a in recent_activities if a.occurred_at.hour < 5]
    if len(late_night) > 3:
        anomalies.append(f"Late night activity detected: {len(late_night)} events between midnight and 5 AM")

    # Check for unusual event type distribution
    if recent_activities:
        type_counts = {}
        for a in recent_activities:
            type_counts[a.event_type] = type_counts.get(a.event_type, 0) + 1

        # If >80% of activity is one type, flag it
        for event_type, count in type_counts.items():
            if count / recent_count > 0.8 and recent_count > 5:
                anomalies.append(f"Concentrated activity: {count}/{recent_count} events are '{event_type}'")

    if not anomalies:
        return None

    # Use AI to provide context on the anomalies
    activity_text = _format_activities_for_prompt(recent_activities[:20])

    prompt = f"""You are a security and productivity analyst. The following anomalies were detected in a developer's activity:

Anomalies:
{chr(10).join(f'- {a}' for a in anomalies)}

Recent activity context:
{activity_text}

Provide a brief analysis (3-5 sentences):
1. Is this likely concerning or benign? (e.g., deadline crunch, timezone travel, compromised account)
2. What might explain this pattern?
3. Any recommended action?

Be balanced — don't alarm unnecessarily but flag genuine concerns."""

    client = get_openai_client()
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a security-aware developer activity analyst."},
            {"role": "user", "content": prompt},
        ],
        max_tokens=300,
        temperature=0.5,
    )

    content = response.choices[0].message.content or "Anomaly detected but analysis unavailable."

    insight = Insight(
        user_id=user_id,
        insight_type="anomaly",
        content=content,
        metadata_={
            "anomalies": anomalies,
            "recent_count": recent_count,
            "avg_daily": round(avg_daily, 1),
            "model": "gpt-4o-mini",
        },
        period_start=last_24h,
        period_end=now,
    )
    db.add(insight)
    await db.commit()
    await db.refresh(insight)
    return insight


async def chat_with_activity(
    db: AsyncSession,
    user_id: UUID,
    user_message: str,
) -> str:
    """Allow users to ask questions about their activity data via AI chat."""
    # Fetch recent activities for context
    since = datetime.now(timezone.utc) - timedelta(days=7)
    activities = await _get_user_activities(db, user_id, since, limit=100)

    activity_context = _format_activities_for_prompt(activities)

    # Compute quick stats
    event_types = {}
    repos = set()
    for a in activities:
        event_types[a.event_type] = event_types.get(a.event_type, 0) + 1
        repo = a.event_data.get("repo_name", "")
        if repo:
            repos.add(repo)

    system_prompt = f"""You are an AI assistant for a developer activity dashboard. You have access to the user's recent activity data (last 7 days).

Activity Stats:
- Total events: {len(activities)}
- Event types: {', '.join(f'{k}: {v}' for k, v in sorted(event_types.items(), key=lambda x: -x[1]))}
- Active repos: {', '.join(list(repos)[:10]) or 'None'}

Recent Activity:
{activity_context}

Answer the user's question based on this data. Be specific, cite actual repos and events. If you don't have enough data to answer, say so. Keep responses concise and helpful."""

    client = get_openai_client()
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=500,
        temperature=0.7,
    )

    return response.choices[0].message.content or "I couldn't generate a response. Please try again."


# --- Helper functions ---

async def _get_user_activities(
    db: AsyncSession,
    user_id: UUID,
    since: datetime,
    limit: int = 200,
) -> list[Activity]:
    """Get activities for a user since a given time."""
    account_ids_result = await db.execute(
        select(ConnectedAccount.id).where(ConnectedAccount.user_id == user_id)
    )
    account_ids = [row[0] for row in account_ids_result.all()]

    if not account_ids:
        return []

    result = await db.execute(
        select(Activity)
        .where(
            Activity.account_id.in_(account_ids),
            Activity.occurred_at >= since,
        )
        .order_by(Activity.occurred_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


def _format_activities_for_prompt(activities: list[Activity], max_items: int = 50) -> str:
    """Format activities into a readable text block for AI prompts."""
    # Static/snapshot event types that aren't real-time activity
    STATIC_EVENTS = {"discord_guild_membership"}

    lines = []
    for a in activities[:max_items]:
        if a.event_type in STATIC_EVENTS:
            continue

        time_str = a.occurred_at.strftime("%Y-%m-%d %H:%M UTC")
        data = a.event_data
        repo = data.get("repo_name", "unknown")

        if a.event_type == "push":
            commits = data.get("commit_count", 0)
            messages = [c.get("message", "") for c in data.get("commits", [])[:3]]
            msg_str = "; ".join(messages) if messages else ""
            lines.append(f"[{time_str}] PUSH to {repo}: {commits} commits - {msg_str}")
        elif a.event_type == "pull_request":
            lines.append(f"[{time_str}] PR {data.get('action', '')} in {repo}: #{data.get('pr_number', '')} {data.get('pr_title', '')}")
        elif a.event_type == "issue":
            lines.append(f"[{time_str}] ISSUE {data.get('action', '')} in {repo}: #{data.get('issue_number', '')} {data.get('issue_title', '')}")
        elif a.event_type == "issue_comment":
            lines.append(f"[{time_str}] COMMENT on {repo} issue #{data.get('issue_number', '')}")
        elif a.event_type == "pr_review":
            lines.append(f"[{time_str}] PR REVIEW ({data.get('review_state', '')}) on {repo} #{data.get('pr_number', '')}")
        elif a.event_type == "google_meeting":
            lines.append(f"[{time_str}] MEETING: {data.get('summary', 'Untitled')} ({data.get('attendee_count', 0)} attendees)")
        elif a.event_type == "google_calendar_event":
            lines.append(f"[{time_str}] CALENDAR: {data.get('summary', 'Untitled')}")
        else:
            lines.append(f"[{time_str}] {a.event_type.upper()} in {repo}")

    return "\n".join(lines) if lines else "No activities found."
