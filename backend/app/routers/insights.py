"""AI Insights routes: summaries, anomaly detection, and chat."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.insight import Insight
from app.models.user import User
from app.schemas.insight import ChatRequest, ChatResponse, InsightResponse
from app.services.ai import (
    chat_with_activity,
    detect_anomalies,
    generate_daily_summary,
    generate_weekly_summary,
)

router = APIRouter(prefix="/insights", tags=["insights"])


@router.post("/summary/daily", response_model=InsightResponse)
async def create_daily_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate an AI-powered daily activity summary."""
    try:
        insight = await generate_daily_summary(db, current_user.id)
        return insight
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate summary: {str(e)}",
        )


@router.post("/summary/weekly", response_model=InsightResponse)
async def create_weekly_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate an AI-powered weekly activity summary."""
    try:
        insight = await generate_weekly_summary(db, current_user.id)
        return insight
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate summary: {str(e)}",
        )


@router.post("/anomalies", response_model=InsightResponse | None)
async def check_anomalies(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Run anomaly detection on recent activity."""
    try:
        insight = await detect_anomalies(db, current_user.id)
        if insight is None:
            return None
        return insight
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Anomaly detection failed: {str(e)}",
        )


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Chat with AI about your activity data."""
    if not request.message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be empty",
        )

    try:
        response = await chat_with_activity(db, current_user.id, request.message)
        return ChatResponse(response=response)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat failed: {str(e)}",
        )


@router.get("/", response_model=list[InsightResponse])
async def list_insights(
    insight_type: str | None = Query(default=None),
    limit: int = Query(default=20, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List past insights for the current user."""
    query = (
        select(Insight)
        .where(Insight.user_id == current_user.id)
        .order_by(Insight.created_at.desc())
        .limit(limit)
    )

    if insight_type:
        query = query.where(Insight.insight_type == insight_type)

    result = await db.execute(query)
    return list(result.scalars().all())
