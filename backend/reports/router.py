import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import desc, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.router import get_current_user
from app.db.models import Portfolio, RiskReport, User
from app.db.session import get_db
from workers.tasks import generate_report_task

router = APIRouter(prefix="/reports", tags=["Reports"])

class ReportGenerateRequest(BaseModel):
    include_ai_narrative: bool = False

class ReportListResponse(BaseModel):
    items: List[dict]
    total: int

@router.post("/generate/{portfolio_id}", status_code=status.HTTP_202_ACCEPTED)
async def trigger_report_generation(
    portfolio_id: uuid.UUID,
    payload: ReportGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Enqueues a background task to generate a PDF report for the portfolio.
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

    # Trigger Celery task
    task = generate_report_task.delay(str(portfolio_id), payload.include_ai_narrative)
    
    return {"task_id": task.id, "status": "PENDING"}

@router.get("/{portfolio_id}")
async def list_portfolio_reports(
    portfolio_id: uuid.UUID,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns a paginated list of all generated RiskReports for a portfolio that have a PDF.
    """
    # Ownership check
    stmt_p = select(Portfolio).where(
        Portfolio.portfolio_id == portfolio_id,
        Portfolio.owner_id == current_user.user_id
    )
    res_p = await db.execute(stmt_p)
    portfolio = res_p.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(status_code=403, detail="Forbidden")

    count_stmt = select(func.count()).select_from(RiskReport).where(
        RiskReport.portfolio_id == portfolio_id,
        RiskReport.pdf_path.isnot(None)
    )
    total = await db.scalar(count_stmt)
    
    stmt_r = select(RiskReport).where(
        RiskReport.portfolio_id == portfolio_id,
        RiskReport.pdf_path.isnot(None)
    ).order_by(desc(RiskReport.generated_at))\
     .offset((page - 1) * limit)\
     .limit(limit)
    
    res_r = await db.execute(stmt_r)
    reports = res_r.scalars().all()
        
    return {
        "total": total,
        "items": [
            {
                "report_id": r.report_id,
                "generated_at": r.generated_at,
                "risk_score": float(r.risk_score) if r.risk_score else None,
                "risk_level": r.risk_level.name if r.risk_level else None,
                "pdf_url": f"/reports/{r.pdf_path}" if r.pdf_path else None
            } for r in reports
        ]
    }

@router.get("/download/{report_id}")
async def get_download_link(
    report_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns the static URL for a specific PDF report.
    Checks ownership via the associated portfolio.
    """
    stmt = select(RiskReport).join(Portfolio).where(
        RiskReport.report_id == report_id,
        Portfolio.owner_id == current_user.user_id
    )
    result = await db.execute(stmt)
    report = result.scalar_one_or_none()

    if not report or not report.pdf_path:
        raise HTTPException(status_code=404, detail="Report not found or PDF not generated")

    return {"download_url": f"/reports/{report.pdf_path}"}
