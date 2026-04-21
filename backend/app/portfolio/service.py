from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.db.models import Portfolio, Holding
from app.portfolio.schemas import (
    PortfolioCreate, 
    PortfolioUpdate, 
    HoldingCreate, 
    HoldingUpdate
)

class PortfolioService:
    """
    Business logic for managing portfolios and their underlying holdings.
    Handles ownership validation, limits, and aggregate calculations.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(self, user_id: UUID) -> List[Portfolio]:
        """
        Retrieves all portfolios for a user, including aggregated metrics 
        (holdings count and total cost basis).
        """
        stmt = (
            select(
                Portfolio,
                func.count(Holding.holding_id).label("holdings_count"),
                func.sum(Holding.quantity * Holding.avg_buy_price).label("total_cost_basis")
            )
            .options(selectinload(Portfolio.holdings)) # Load empty or existing holdings
            .outerjoin(Holding, Portfolio.portfolio_id == Holding.portfolio_id)
            .where(Portfolio.owner_id == user_id)
            .group_by(Portfolio.portfolio_id)
            .order_by(Portfolio.created_at.desc())
        )
        
        result = await self.db.execute(stmt)
        portfolios = []
        
        for row in result:
            p = row.Portfolio
            # Dynamically attach aggregated attributes for the response schema
            p.holdings_count = int(row.holdings_count or 0)
            p.total_cost_basis = float(row.total_cost_basis or 0.0)
            portfolios.append(p)
            
        return portfolios

    async def create(self, user_id: UUID, data: PortfolioCreate) -> Portfolio:
        """
        Creates a new portfolio. Enforces a limit of 10 portfolios per user.
        """
        # Enforce portfolio limit
        count_stmt = select(func.count()).select_from(Portfolio).where(Portfolio.owner_id == user_id)
        current_count = await self.db.scalar(count_stmt)
        
        if current_count >= 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Portfolio limit reached. You can only have up to 10 portfolios."
            )
        
        new_portfolio = Portfolio(
            owner_id=user_id,
            name=data.name,
            description=data.description,
            base_currency=data.base_currency
        )
        new_portfolio.holdings = [] # Prevent lazy-load error during serialization
        self.db.add(new_portfolio)
        await self.db.flush()
        
        # Initialize display-only attributes
        new_portfolio.holdings_count = 0
        new_portfolio.total_cost_basis = 0.0
        return new_portfolio

    async def get_by_id(self, portfolio_id: UUID, user_id: UUID) -> Portfolio:
        """
        Fetches a specific portfolio by ID, including its holdings.
        Validates ownership and existence.
        """
        stmt = (
            select(Portfolio)
            .options(selectinload(Portfolio.holdings))
            .where(Portfolio.portfolio_id == portfolio_id)
        )
        result = await self.db.execute(stmt)
        portfolio = result.scalar_one_or_none()
        
        if not portfolio:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail="Portfolio not found"
            )
        
        if portfolio.owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, 
                detail="Not authorized to access this portfolio"
            )
        
        # Attach aggregated metrics
        portfolio.holdings_count = len(portfolio.holdings)
        portfolio.total_cost_basis = sum(float(h.quantity * h.avg_buy_price) for h in portfolio.holdings)
        
        return portfolio

    async def update(self, portfolio_id: UUID, user_id: UUID, data: PortfolioUpdate) -> Portfolio:
        """
        Updates portfolio metadata.
        """
        portfolio = await self.get_by_id(portfolio_id, user_id)
        
        if data.name is not None:
            portfolio.name = data.name
        if data.description is not None:
            portfolio.description = data.description
        if data.base_currency is not None:
            portfolio.base_currency = data.base_currency
            
        await self.db.flush()
        return portfolio

    async def delete(self, portfolio_id: UUID, user_id: UUID) -> None:
        """
        Deletes a portfolio and all its holdings (via DB cascade).
        """
        portfolio = await self.get_by_id(portfolio_id, user_id)
        await self.db.delete(portfolio)
        await self.db.flush()

    async def add_holding(self, portfolio_id: UUID, user_id: UUID, data: HoldingCreate) -> Holding:
        """
        Adds a single stock position to a portfolio.
        """
        await self.get_by_id(portfolio_id, user_id) # validates ownership
        
        new_holding = Holding(
            portfolio_id=portfolio_id,
            stock_symbol=data.stock_symbol,
            quantity=data.quantity,
            avg_buy_price=data.avg_buy_price,
            purchase_date=data.purchase_date
        )
        self.db.add(new_holding)
        await self.db.flush()
        return new_holding

    async def update_holding(
        self, 
        portfolio_id: UUID, 
        holding_id: UUID, 
        user_id: UUID, 
        data: HoldingUpdate
    ) -> Holding:
        """
        Updates an existing holding's quantity or cost basis.
        """
        await self.get_by_id(portfolio_id, user_id) # validates ownership
        
        stmt = select(Holding).where(and_(
            Holding.holding_id == holding_id, 
            Holding.portfolio_id == portfolio_id
        ))
        result = await self.db.execute(stmt)
        holding = result.scalar_one_or_none()
        
        if not holding:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail="Holding not found in this portfolio"
            )
        
        if data.quantity is not None:
            holding.quantity = data.quantity
        if data.avg_buy_price is not None:
            holding.avg_buy_price = data.avg_buy_price
            
        await self.db.flush()
        return holding

    async def delete_holding(self, portfolio_id: UUID, holding_id: UUID, user_id: UUID) -> None:
        """
        Removes a holding from a portfolio.
        """
        await self.get_by_id(portfolio_id, user_id) # validates ownership
        
        stmt = select(Holding).where(and_(
            Holding.holding_id == holding_id, 
            Holding.portfolio_id == portfolio_id
        ))
        result = await self.db.execute(stmt)
        holding = result.scalar_one_or_none()
        
        if not holding:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail="Holding not found"
            )
        
        await self.db.delete(holding)
        await self.db.flush()

    async def bulk_holdings_upsert(self, portfolio_id: UUID, user_id: UUID, holdings_data: List[Dict[str, Any]]) -> int:
        """
        Processes a list of holdings for a portfolio. 
        Updates existing ones (by symbol) or creates new ones.
        """
        # Ownership check
        await self.get_by_id(portfolio_id, user_id)
        
        count = 0
        for data in holdings_data:
            symbol = data["symbol"]
            # Check if holding already exists for this symbol in this portfolio
            stmt = select(Holding).where(and_(
                Holding.portfolio_id == portfolio_id,
                Holding.stock_symbol == symbol
            ))
            result = await self.db.execute(stmt)
            holding = result.scalar_one_or_none()
            
            if holding:
                # Update existing
                holding.quantity = data["quantity"]
                holding.avg_buy_price = data["avg_buy_price"]
                holding.purchase_date = data["purchase_date"]
            else:
                # Create new
                holding = Holding(
                    portfolio_id=portfolio_id,
                    stock_symbol=symbol,
                    quantity=data["quantity"],
                    avg_buy_price=data["avg_buy_price"],
                    purchase_date=data["purchase_date"]
                )
                self.db.add(holding)
            count += 1
            
        await self.db.flush()
        return count
