"""
RiskLoom – Alembic migration environment (async PostgreSQL).

Key design decisions:
  - DATABASE_URL is read from app settings at runtime so the same .env used by
    the API is also used by migrations — no duplication.
  - Offline mode converts the asyncpg URL to a synchronous psycopg2 URL because
    Alembic's offline mode generates SQL without hitting the database, making the
    async driver unnecessary (and incompatible with offline rendering).
  - Online mode uses async_engine_from_config with NullPool so each migration run
    gets a fresh connection and the engine is fully disposed afterwards.
  - target_metadata is set to Base.metadata after importing all model modules so
    autogenerate --autogenerate detects schema drift correctly.
"""

from __future__ import annotations

import asyncio
import os
import sys
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# ── Ensure the backend/ package root is on sys.path ──────────────────────────
# alembic is run from backend/, so `app` is importable without modification,
# but we guard explicitly for edge cases (e.g. running from project root).
_backend_dir = os.path.dirname(os.path.dirname(__file__))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

# ── Import settings + all models so autogenerate picks them up ────────────────
from app.core.config import settings          # noqa: E402
from app.db.base import Base                  # noqa: E402
import app.db.models  # noqa: E402, F401 — side-effect import registers all tables

# ── Alembic config object ─────────────────────────────────────────────────────
config = context.config

# Logging setup (reads [loggers] / [handlers] from alembic.ini)
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Wire up metadata for --autogenerate
target_metadata = Base.metadata


# ── URL helpers ───────────────────────────────────────────────────────────────

def _async_url() -> str:
    """Return the asyncpg DATABASE_URL from settings."""
    return settings.DATABASE_URL


def _sync_url() -> str:
    """
    Convert the asyncpg URL to a synchronous psycopg2 URL for offline mode.
    e.g. postgresql+asyncpg://... → postgresql+psycopg2://...
    """
    return _async_url().replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)


# ── Offline migration (no live DB connection) ─────────────────────────────────

def run_migrations_offline() -> None:
    """
    Emit migration SQL to stdout without connecting to the database.
    Useful for generating SQL scripts to review or apply manually.
    """
    context.configure(
        url=_sync_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,           # detect column type changes
        compare_server_default=True, # detect server_default changes
    )
    with context.begin_transaction():
        context.run_migrations()


# ── Online migration helpers ───────────────────────────────────────────────────

def _do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def _run_async_migrations() -> None:
    """Create a fresh async engine, run migrations, then dispose."""
    cfg_section = config.get_section(config.config_ini_section, {})
    cfg_section["sqlalchemy.url"] = _async_url()

    connectable = async_engine_from_config(
        cfg_section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,   # one connection per migration run
    )

    async with connectable.connect() as connection:
        await connection.run_sync(_do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Entry point for online (connected) migration mode."""
    asyncio.run(_run_async_migrations())


# ── Dispatch ──────────────────────────────────────────────────────────────────

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
