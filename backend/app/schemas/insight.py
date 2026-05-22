from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class InsightResponse(BaseModel):
    id: UUID
    insight_type: str
    content: str
    metadata_: dict | None = None
    period_start: datetime | None
    period_end: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str
