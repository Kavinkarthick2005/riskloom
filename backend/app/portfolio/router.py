from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status, Response, UploadFile, File, HTTPException
import os
import time
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import User
from app.auth.middleware import get_current_user
from app.portfolio.schemas import (
    PortfolioCreate, 
    PortfolioResponse, 
    PortfolioUpdate,
    HoldingCreate,
    HoldingResponse,
    HoldingUpdate
)
from app.portfolio.service import PortfolioService
from app.portfolio.csv_parser import CSVParser
from app.market.client import market_service

router = APIRouter(prefix="/portfolios", tags=["Portfolios"])

async def get_portfolio_service(db: AsyncSession = Depends(get_db)) -> PortfolioService:
    """Dependency provider for the PortfolioService."""
    return PortfolioService(db)

@router.get("", response_model=List[PortfolioResponse])
async def list_portfolios(
    user: User = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service)
):
    """List all portfolios owned by the current user."""
    return await service.get_all(user.user_id)

@router.post("", response_model=PortfolioResponse, status_code=status.HTTP_201_CREATED)
async def create_portfolio(
    data: PortfolioCreate,
    user: User = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service)
):
    """Create a new portfolio for the current user."""
    return await service.create(user.user_id, data)

@router.get("/{portfolio_id}", response_model=PortfolioResponse)
async def get_portfolio(
    portfolio_id: UUID,
    user: User = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service)
):
    """Get detailed information about a specific portfolio, including all holdings."""
    return await service.get_by_id(portfolio_id, user.user_id)

@router.get("/{portfolio_id}/holdings", response_model=List[HoldingResponse])
async def list_holdings(
    portfolio_id: UUID,
    user: User = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service)
):
    """List all holdings within a specific portfolio."""
    portfolio = await service.get_by_id(portfolio_id, user.user_id)
    return portfolio.holdings

@router.put("/{portfolio_id}", response_model=PortfolioResponse)
async def update_portfolio(
    portfolio_id: UUID,
    data: PortfolioUpdate,
    user: User = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service)
):
    """Update a portfolio's name, description, or base currency."""
    return await service.update(portfolio_id, user.user_id, data)

@router.delete("/{portfolio_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_portfolio(
    portfolio_id: UUID,
    user: User = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service)
):
    """Delete a portfolio and all its associated data."""
    await service.delete(portfolio_id, user.user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.post("/{portfolio_id}/holdings", response_model=HoldingResponse, status_code=status.HTTP_201_CREATED)
async def add_holding(
    portfolio_id: UUID,
    data: HoldingCreate,
    user: User = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service)
):
    """Add a new stock holding to a specific portfolio."""
    return await service.add_holding(portfolio_id, user.user_id, data)

@router.put("/{portfolio_id}/holdings/{holding_id}", response_model=HoldingResponse)
async def update_holding(
    portfolio_id: UUID,
    holding_id: UUID,
    data: HoldingUpdate,
    user: User = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service)
):
    """Update an existing holding's quantity or average buy price."""
    return await service.update_holding(portfolio_id, holding_id, user.user_id, data)

@router.delete("/{portfolio_id}/holdings/{holding_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_holding(
    portfolio_id: UUID,
    holding_id: UUID,
    user: User = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service)
):
    """Remove a holding from a portfolio."""
    await service.delete_holding(portfolio_id, holding_id, user.user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.post("/{portfolio_id}/upload-csv")
async def upload_portfolio_csv(
    portfolio_id: UUID,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service)
):
    """
    Uploads a CSV file to add or update holdings in a portfolio.
    Checks for file type, size, and validates each row against market data.
    """
    # 1. Validate content type
    allowed_types = ["text/csv", "application/vnd.ms-excel", "text/x-csv", "application/csv"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type: {file.content_type}. Only CSV files are allowed."
        )
    
    # 2. Validate file size (max 5MB)
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceed 5MB limit"
        )
    
    # 3. Save file locally (NO S3)
    upload_dir = "/app/uploads"
    os.makedirs(upload_dir, exist_ok=True)
    filename = f"{portfolio_id}_{int(time.time())}.csv"
    file_path = os.path.join(upload_dir, filename)
    
    with open(file_path, "wb") as f:
        f.write(content)
        
    # 4. Get existing portfolio data for merging logic
    portfolio = await service.get_by_id(portfolio_id, user.user_id)
    existing_holdings = {
        h.stock_symbol: {
            "quantity": float(h.quantity), 
            "avg_buy_price": float(h.avg_buy_price),
            "purchase_date": h.purchase_date.isoformat() if h.purchase_date else None
        } 
        for h in portfolio.holdings
    }
    
    # 5. Parse and validate CSV
    parser = CSVParser()
    parse_result = await parser.parse_and_validate(content, existing_holdings, market_service)
    
    # 6. Bulk upsert valid rows
    if parse_result["valid_rows"]:
        imported_count = await service.bulk_holdings_upsert(
            portfolio_id, 
            user.user_id, 
            parse_result["valid_rows"]
        )
    else:
        imported_count = 0
        
    return {
        "valid_count": parse_result["valid_count"],
        "invalid_count": parse_result["invalid_count"],
        "invalid_rows": parse_result["invalid_rows"],
        "message": f"{imported_count} holdings imported/merged successfully"
    }
