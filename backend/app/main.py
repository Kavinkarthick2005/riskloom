"""
RiskLoom – FastAPI Application Entry Point
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings

logger = logging.getLogger(__name__)

# ── Stub routers (replace with real router modules as features are built) ──────

def _stub_router(prefix: str) -> APIRouter:
    """Create a minimal router that returns 501 for every path to signal WIP."""
    router = APIRouter()

    @router.get("/", summary=f"{prefix.strip('/').capitalize()} stub")
    async def _stub() -> JSONResponse:
        return JSONResponse(
            status_code=501,
            content={"detail": f"{prefix} is not yet implemented"},
        )

    return router


auth_router     = _stub_router("auth")
portfolio_router = _stub_router("portfolio")
market_router   = _stub_router("market")
risk_router     = _stub_router("risk")
alerts_router   = _stub_router("alerts")
reports_router  = _stub_router("reports")


# ── Application lifespan (startup / shutdown) ──────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Run startup tasks before yielding and shutdown tasks after."""
    logger.info("🚀  RiskLoom API starting up …")
    # Future: initialise DB engine, Redis pool, Firebase app, etc.
    yield
    logger.info("🛑  RiskLoom API shutting down …")


# ── FastAPI application ────────────────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "RiskLoom — Portfolio Risk Analysis System. "
        "Real-time risk metrics, alerts, and AI-powered insights."
    ),
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(auth_router,      prefix="/api/auth",      tags=["Auth"])
app.include_router(portfolio_router, prefix="/api/portfolio", tags=["Portfolio"])
app.include_router(market_router,    prefix="/api/market",    tags=["Market"])
app.include_router(risk_router,      prefix="/api/risk",      tags=["Risk"])
app.include_router(alerts_router,    prefix="/api/alerts",    tags=["Alerts"])
app.include_router(reports_router,   prefix="/api/reports",   tags=["Reports"])


# ── Core endpoints ────────────────────────────────────────────────────────────

@app.get(
    "/api/health",
    tags=["System"],
    summary="Health check",
    response_description="Service status and version",
)
async def health() -> dict:
    """Lightweight probe used by Docker healthchecks and load balancers."""
    return {"status": "ok", "version": settings.APP_VERSION}
