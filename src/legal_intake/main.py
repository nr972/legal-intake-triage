from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from legal_intake.config import settings
import legal_intake.database as database
from legal_intake.routers import dashboard, request_types, requests, routing, team
from legal_intake.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize database and seed sample data on startup."""
    database.init_db()
    if settings.SEED_ON_STARTUP:
        db = database.SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title="Legal Intake & Triage API",
    description="AI-powered legal request intake, classification, and routing",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(requests.router)
app.include_router(request_types.router)
app.include_router(team.router)
app.include_router(routing.router)
app.include_router(dashboard.router)


@app.get("/api/health")
def health_check() -> dict:
    return {
        "status": "healthy",
        "ai_enabled": settings.ai_enabled,
    }
