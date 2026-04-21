from datetime import date, datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, field_validator

# ── Holding Schemas ──────────────────────────────────────────────────────────

class HoldingCreate(BaseModel):
    """Schema for adding a new stock position."""
    stock_symbol: str
    quantity: float = Field(..., gt=0, description="Number of shares bought")
    avg_buy_price: float = Field(..., gt=0, description="Weighted average cost per share")
    purchase_date: date

    @field_validator("stock_symbol")
    @classmethod
    def uppercase_symbol(cls, v: str) -> str:
        """Ensure stock symbols are always stored in uppercase (e.g., aapl -> AAPL)."""
        return v.upper().strip()

class HoldingUpdate(BaseModel):
    """Schema for updating an existing position's quantity or cost basis."""
    quantity: Optional[float] = Field(None, gt=0)
    avg_buy_price: Optional[float] = Field(None, gt=0)

class HoldingResponse(BaseModel):
    """Detailed view of a single holding."""
    holding_id: UUID
    stock_symbol: str
    quantity: float
    avg_buy_price: float
    purchase_date: date
    created_at: datetime

    class Config:
        from_attributes = True


# ── Portfolio Schemas ────────────────────────────────────────────────────────

class PortfolioCreate(BaseModel):
    """Schema for creating a new named portfolio."""
    name: str = Field(..., max_length=150)
    description: Optional[str] = None
    base_currency: str = "USD"

class PortfolioUpdate(BaseModel):
    """Schema for updating portfolio metadata."""
    name: Optional[str] = Field(None, max_length=150)
    description: Optional[str] = None
    base_currency: Optional[str] = None

class PortfolioResponse(BaseModel):
    """
    Summary view of a portfolio.
    Includes calculated totals like holdings count and total cost basis.
    """
    portfolio_id: UUID
    name: str
    description: Optional[str]
    base_currency: str
    created_at: datetime
    holdings_count: int = 0
    total_cost_basis: float = 0.0
    
    # Optional nested holdings for the detail view
    holdings: Optional[List[HoldingResponse]] = None

    class Config:
        from_attributes = True
