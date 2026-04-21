from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.router import get_current_user
from app.db.models import AlertConfig, Portfolio, RiskAlert, User
from app.db.session import get_db
from app.alerts.schemas import (
    AlertConfigCreate,
    AlertConfigResponse,
    AlertHistoryResponse,
    RiskAlertResponse,
)

router = APIRouter(tags=["Alerts"])


@router.get("/config/{portfolio_id}", response_model=List[AlertConfigResponse])
async def get_alert_configs(
    portfolio_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns all alert configurations for a specific portfolio.
    """
    # Verify ownership
    stmt = select(Portfolio).where(
        Portfolio.portfolio_id == portfolio_id,
        Portfolio.owner_id == current_user.user_id
    )
    result = await db.execute(stmt)
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found or access denied"
        )

    stmt_configs = select(AlertConfig).where(AlertConfig.portfolio_id == portfolio_id)
    result_configs = await db.execute(stmt_configs)
    return result_configs.scalars().all()


@router.put("/config/{portfolio_id}", response_model=List[AlertConfigResponse])
async def upsert_alert_configs(
    portfolio_id: uuid.UUID,
    configs_in: List[AlertConfigCreate],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Upserts (updates or creates) alert configurations for a portfolio.
    Matches by alert_type.
    """
    # Verify ownership
    stmt = select(Portfolio).where(
        Portfolio.portfolio_id == portfolio_id,
        Portfolio.owner_id == current_user.user_id
    )
    result = await db.execute(stmt)
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found or access denied"
        )

    # Get existing configs
    stmt_existing = select(AlertConfig).where(AlertConfig.portfolio_id == portfolio_id)
    result_existing = await db.execute(stmt_existing)
    existing_configs = {c.alert_type: c for c in result_existing.scalars().all()}

    updated_configs = []
    for config_in in configs_in:
        if config_in.alert_type in existing_configs:
            # Update
            config = existing_configs[config_in.alert_type]
            config.threshold_value = config_in.threshold_value
            config.is_active = config_in.is_active
        else:
            # Create
            config = AlertConfig(
                portfolio_id=portfolio_id,
                alert_type=config_in.alert_type,
                threshold_value=config_in.threshold_value,
                is_active=config_in.is_active
            )
            db.add(config)
        updated_configs.append(config)

    await db.commit()
    return updated_configs


@router.get("/{portfolio_id}", response_model=AlertHistoryResponse)
async def get_alert_history(
    portfolio_id: uuid.UUID,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns a paginated history of triggered alerts for a portfolio.
    """
    # Verify ownership
    stmt = select(Portfolio).where(
        Portfolio.portfolio_id == portfolio_id,
        Portfolio.owner_id == current_user.user_id
    )
    result = await db.execute(stmt)
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found or access denied"
        )

    # Count total
    from sqlalchemy import func
    count_stmt = select(func.count()).select_from(RiskAlert).where(RiskAlert.portfolio_id == portfolio_id)
    total = await db.scalar(count_stmt)
    
    # Get items
    stmt_alerts = select(RiskAlert).where(RiskAlert.portfolio_id == portfolio_id)\
        .order_by(desc(RiskAlert.triggered_at))\
        .offset((page - 1) * limit)\
        .limit(limit)
    
    result_alerts = await db.execute(stmt_alerts)
    alerts = result_alerts.scalars().all()

    return {
        "items": alerts,
        "total": total,
        "page": page,
        "limit": limit
    }


@router.put("/{alert_id}/read", response_model=RiskAlertResponse)
async def mark_alert_as_read(
    alert_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Marks a single triggered alert as read.
    """
    stmt = select(RiskAlert).join(Portfolio).where(
        RiskAlert.alert_id == alert_id,
        Portfolio.owner_id == current_user.user_id
    )
    result = await db.execute(stmt)
    alert = result.scalar_one_or_none()

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )

    alert.is_read = True
    await db.commit()
    await db.refresh(alert)
    return alert


@router.put("/{portfolio_id}/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_alerts_as_read(
    portfolio_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Marks all alerts for a specific portfolio as read.
    """
    # Verify ownership
    stmt = select(Portfolio).where(
        Portfolio.portfolio_id == portfolio_id,
        Portfolio.owner_id == current_user.user_id
    )
    result = await db.execute(stmt)
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found or access denied"
        )

    upd_stmt = update(RiskAlert).where(
        RiskAlert.portfolio_id == portfolio_id,
        RiskAlert.is_read == False
    ).values(is_read=True)
    
    await db.execute(upd_stmt)
    await db.commit()
    return None
