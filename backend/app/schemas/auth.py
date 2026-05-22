from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class AuthorizeResponse(BaseModel):
    authorize_url: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: UUID
    email: str
    display_name: str | None
    avatar_url: str | None

    class Config:
        from_attributes = True


class ConnectedAccountResponse(BaseModel):
    id: UUID
    provider: str
    provider_username: str | None
    connected_at: datetime

    class Config:
        from_attributes = True
