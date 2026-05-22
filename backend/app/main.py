from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.routers import health, auth, accounts, activities, insights


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # Startup
    print(f"Starting {settings.app_name} v0.1.0...")
    print(f"  Database: {'configured' if settings.database_url else 'NOT configured'}")
    print(f"  GitHub OAuth: {'configured' if settings.github_client_id else 'NOT configured'}")
    print(f"  OpenAI: {'configured' if settings.openai_api_key else 'NOT configured'}")
    yield
    # Shutdown
    print("Shutting down...")


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="AI-powered Activity Intelligence Dashboard API",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins in dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register routers
app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(accounts.router, prefix="/api")
app.include_router(activities.router, prefix="/api")
app.include_router(insights.router, prefix="/api")
