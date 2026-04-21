from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from celery.result import AsyncResult

from app.db.session import get_db
from app.auth.router import get_current_user
from app.db.models import User, Portfolio, Holding, RiskReport
from workers.tasks import run_risk_analysis
from analytics.technical import TechnicalAnalyzer
from app.market.client import market_service

router = APIRouter(prefix="/risk", tags=["Risk Analysis"])

@router.post("/analyse/{portfolio_id}", status_code=status.HTTP_202_ACCEPTED)
async def analyse_portfolio(
    portfolio_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Triggers an asynchronous risk analysis task for a specific portfolio.
    Verifies ownership and minimum holding requirements.
    """
    stmt = select(Portfolio).where(
        Portfolio.portfolio_id == portfolio_id,
        Portfolio.owner_id == current_user.user_id
    )
    result = await db.execute(stmt)
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Portfolio not found or not owned by user"
        )
        
    stmt_h = select(func.count()).select_from(Holding).where(Holding.portfolio_id == portfolio_id)
    holdings_count = await db.scalar(stmt_h)
    if holdings_count < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Portfolio must have at least 2 holdings for a valid risk analysis"
        )
        
    # Trigger Celery task
    task = run_risk_analysis.delay(str(portfolio_id))
    
    return {"task_id": task.id, "status": "PENDING"}

@router.get("/status/{task_id}")
async def get_task_status(task_id: str, current_user: User = Depends(get_current_user)):
    """
    Checks the status of a Celery risk analysis task.
    """
    result = AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": result.state,
        "result": result.result if result.ready() else None
    }

@router.get("/results/{portfolio_id}")
async def get_latest_results(
    portfolio_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves the most recent RiskReport for the given portfolio.
    """
    # Verify ownership
    stmt = select(Portfolio).where(
        Portfolio.portfolio_id == portfolio_id,
        Portfolio.owner_id == current_user.user_id
    )
    result = await db.execute(stmt)
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(status_code=403, detail="Forbidden")

    stmt_r = select(RiskReport).where(
        RiskReport.portfolio_id == portfolio_id
    ).order_by(desc(RiskReport.generated_at))
    result_r = await db.execute(stmt_r)
    report = result_r.scalars().first()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No analysis results found for this portfolio"
        )
        
    return report

@router.get("/technicals/{portfolio_id}")
async def get_technicals(
    portfolio_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Fetches the latest technical indicators for all holdings in the portfolio.
    """
    # Ownership check
    stmt = select(Portfolio).where(
        Portfolio.portfolio_id == portfolio_id,
        Portfolio.owner_id == current_user.user_id
    )
    result = await db.execute(stmt)
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(status_code=403, detail="Forbidden")

    # Compute technicals
    analyzer = TechnicalAnalyzer()
    results = await analyzer.compute_for_portfolio(str(portfolio_id), db, market_service)
    return results

@router.get("/history/{portfolio_id}")
async def get_risk_history(
    portfolio_id: UUID,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns a paginated list of historical risk reports for a portfolio.
    """
    stmt = select(Portfolio).where(
        Portfolio.portfolio_id == portfolio_id,
        Portfolio.owner_id == current_user.user_id
    )
    result = await db.execute(stmt)
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(status_code=403, detail="Forbidden")

    offset = (page - 1) * limit
    stmt_h = select(RiskReport).where(
        RiskReport.portfolio_id == portfolio_id
    ).order_by(desc(RiskReport.generated_at)).offset(offset).limit(limit)
    result_h = await db.execute(stmt_h)
    reports = result_h.scalars().all()
    
    return reports
