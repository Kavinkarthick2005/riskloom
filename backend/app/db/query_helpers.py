from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Portfolio, RiskAlert, RiskReport


async def get_latest_risk_report(
    portfolio_id: uuid.UUID, 
    db: AsyncSession
) -> Optional[RiskReport]:
    """
    Retrieves the most recently generated risk report for a specific portfolio.
    Leverages idx_risk_reports_portfolio_date for O(log n) efficiency.
    """
    stmt = (
        select(RiskReport)
        .where(RiskReport.portfolio_id == portfolio_id)
        .order_by(RiskReport.generated_at.desc())
        .limit(1)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_unread_count(
    portfolio_id: uuid.UUID, 
    db: AsyncSession
) -> int:
    """
    Returns the count of unread alerts for a specific portfolio.
    Optimized by idx_risk_alerts_portfolio_read.
    """
    stmt = (
        select(func.count())
        .select_from(RiskAlert)
        .where(
            RiskAlert.portfolio_id == portfolio_id, 
            RiskAlert.is_read == False
        )
    )
    result = await db.execute(stmt)
    return result.scalar() or 0


async def get_portfolio_full(
    portfolio_id: uuid.UUID, 
    db: AsyncSession
) -> Optional[Portfolio]:
    """
    Retrieves a portfolio along with all its holdings in a single query.
    Uses selectinload to avoid N+1 query issues during serialization.
    """
    stmt = (
        select(Portfolio)
        .options(selectinload(Portfolio.holdings))
        .where(Portfolio.portfolio_id == portfolio_id)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
