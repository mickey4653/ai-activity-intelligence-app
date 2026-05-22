from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # Application
    app_name: str = "Activity Intelligence Dashboard"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://aidashboard:changeme_in_production@localhost:5432/activity_intelligence"

    # Security
    secret_key: str = "dev-secret-key-change-in-production"
    encryption_key: str = ""
    access_token_expire_minutes: int = 60 * 24  # 24 hours

    # CORS
    backend_cors_origins: List[str] = ["http://localhost:5173"]

    # GitHub OAuth
    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: str = "http://localhost:8000/api/auth/github/callback"

    # Discord OAuth
    discord_client_id: str = ""
    discord_client_secret: str = ""
    discord_redirect_uri: str = "http://localhost:8000/api/auth/discord/callback"

    # Google OAuth
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/auth/google/callback"

    # OpenAI
    openai_api_key: str = ""

    class Config:
        env_file = ("../.env", ".env")
        case_sensitive = False
        extra = "ignore"


settings = Settings()
