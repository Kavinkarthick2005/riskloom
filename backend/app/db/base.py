"""
RiskLoom – Async SQLAlchemy Engine & Declarative Base
Reads DATABASE_URL from the central settings object so there is a single
source of truth for configuration.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


# ── Declarative base (imported by every model module) ─────────────────────────

class Base(DeclarativeBase):
    """Shared metadata container for all ORM models."""
    pass


# ── Async engine ──────────────────────────────────────────────────────────────

engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,           # SQL logging in DEBUG mode only
    future=True,                   # enforce SQLAlchemy 2.0 behaviour
    pool_pre_ping=True,            # discard stale connections before use
    pool_size=10,                  # connections kept open per worker
    max_overflow=20,               # burst capacity above pool_size
    pool_recycle=3600,             # recycle connections after 1 hour
)


# ── Session factory ────────────────────────────────────────────────────────────

AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,   # keep attributes accessible after commit
    autoflush=False,          # explicit flush gives better control in async code
    autocommit=False,
)
