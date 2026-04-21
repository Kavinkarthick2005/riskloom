import pytest
import pandas as pd
import numpy as np
from unittest.mock import MagicMock, AsyncMock
from analytics.risk_engine import RiskEngine

@pytest.mark.asyncio
async def test_volatility_positive(test_db, sample_portfolio, sample_holdings, mock_price_df):
    engine = RiskEngine()
    market_service = MagicMock()
    # market_service.get_history is decorated with @staticmethod or similar? 
    # No, it's an instance method in the risk engine call.
    market_service.get_history = AsyncMock(side_effect=lambda symbol, period: mock_price_df(symbol))
    
    result = await engine.compute(str(sample_portfolio.portfolio_id), test_db, market_service)
    assert result.volatility > 0

@pytest.mark.asyncio
async def test_var_ordering(test_db, sample_portfolio, sample_holdings, mock_price_df):
    engine = RiskEngine()
    market_service = MagicMock()
    market_service.get_history = AsyncMock(side_effect=lambda symbol, period: mock_price_df(symbol))
    
    result = await engine.compute(str(sample_portfolio.portfolio_id), test_db, market_service)
    # VaR is typically negative (loss), so absolute value should be larger for 99% confidence
    assert abs(result.var_99) >= abs(result.var_95)

@pytest.mark.asyncio
async def test_sharpe_finite(test_db, sample_portfolio, sample_holdings, mock_price_df):
    engine = RiskEngine()
    market_service = MagicMock()
    market_service.get_history = AsyncMock(side_effect=lambda symbol, period: mock_price_df(symbol))
    
    result = await engine.compute(str(sample_portfolio.portfolio_id), test_db, market_service)
    assert result.sharpe_ratio is not None
    assert not np.isnan(float(result.sharpe_ratio))

@pytest.mark.asyncio
async def test_risk_score_range(test_db, sample_portfolio, sample_holdings, mock_price_df):
    engine = RiskEngine()
    market_service = MagicMock()
    market_service.get_history = AsyncMock(side_effect=lambda symbol, period: mock_price_df(symbol))
    
    result = await engine.compute(str(sample_portfolio.portfolio_id), test_db, market_service)
    assert 0 <= result.risk_score <= 100

@pytest.mark.asyncio
async def test_risk_level_valid(test_db, sample_portfolio, sample_holdings, mock_price_df):
    engine = RiskEngine()
    market_service = MagicMock()
    market_service.get_history = AsyncMock(side_effect=lambda symbol, period: mock_price_df(symbol))
    
    result = await engine.compute(str(sample_portfolio.portfolio_id), test_db, market_service)
    assert result.risk_level in {"LOW", "MODERATE", "HIGH", "CRITICAL"}

@pytest.mark.asyncio
async def test_single_holding_diversification(test_db, sample_user, mock_price_df):
    # Create portfolio with 1 holding
    from app.db.models import Portfolio, Holding
    from datetime import date
    
    portfolio = Portfolio(owner_id=sample_user.user_id, name="Single Portfolio", base_currency="USD")
    test_db.add(portfolio)
    await test_db.commit()
    await test_db.refresh(portfolio)
    
    holding = Holding(portfolio_id=portfolio.portfolio_id, stock_symbol="AAPL", quantity=100, avg_buy_price=150, purchase_date=date(2023,1,1))
    test_db.add(holding)
    await test_db.commit()
    
    engine = RiskEngine()
    market_service = MagicMock()
    market_service.get_history = AsyncMock(side_effect=lambda symbol, period: mock_price_df(symbol))
    
    result = await engine.compute(str(portfolio.portfolio_id), test_db, market_service)
    # HHI for 1 holding = 1.0. Diversification = (1-1.0) * min(1/10, 1) = 0.
    assert result.diversification_index < 0.15

@pytest.mark.asyncio
async def test_5_equal_holdings_diversification(test_db, sample_user, mock_price_df):
    from app.db.models import Portfolio, Holding
    from datetime import date
    
    portfolio = Portfolio(owner_id=sample_user.user_id, name="Many Portfolio", base_currency="USD")
    test_db.add(portfolio)
    await test_db.commit()
    await test_db.refresh(portfolio)
    
    for i in range(5):
        holding = Holding(
            portfolio_id=portfolio.portfolio_id, 
            stock_symbol=f"S{i}", 
            quantity=10, 
            avg_buy_price=100, 
            purchase_date=date(2023,1,1)
        )
        test_db.add(holding)
    await test_db.commit()
    
    engine = RiskEngine()
    market_service = MagicMock()
    market_service.get_history = AsyncMock(side_effect=lambda symbol, period: mock_price_df(symbol))
    
    result = await engine.compute(str(portfolio.portfolio_id), test_db, market_service)
    # HHI = 5 * (0.2^2) = 5 * 0.04 = 0.2
    # Diversification = (1 - 0.2) * (5/10) = 0.8 * 0.5 = 0.4
    assert result.diversification_index > 0.35

@pytest.mark.asyncio
async def test_insufficient_data(test_db, sample_portfolio, sample_holdings, mock_price_df):
    engine = RiskEngine()
    market_service = MagicMock()
    # Mock data with only 30 days
    market_service.get_history = AsyncMock(side_effect=lambda symbol, period: mock_price_df(symbol, periods=30))
    
    result = await engine.compute(str(sample_portfolio.portfolio_id), test_db, market_service)
    assert result.insufficient_data is True
