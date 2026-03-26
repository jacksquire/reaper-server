"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from reaper.core.config import settings
from reaper.core.events import get_event_bus
from reaper.api import dashboard, webhooks, analytics


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    event_bus = get_event_bus()
    await event_bus.connect()

    yield

    # Shutdown
    await event_bus.disconnect()


app = FastAPI(
    title="The Reaper",
    description="Autonomous Marketing Operations System",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(dashboard.router, prefix="/api", tags=["dashboard"])
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["webhooks"])
app.include_router(analytics.router, prefix="/api/clients", tags=["analytics"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "The Reaper",
        "version": "0.1.0",
        "status": "operational",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    from reaper.core.database import test_connection

    db_ok = test_connection()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected",
    }
