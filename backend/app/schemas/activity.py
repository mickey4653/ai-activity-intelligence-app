from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ActivityResponse(BaseModel):
    id: UUID
    event_type: str
    event_data: dict
    occurred_at: datetime
    source_id: str | None

    class Config:
        from_attributes = True


class SyncResponse(BaseModel):
    new_activities: int
    message: str
