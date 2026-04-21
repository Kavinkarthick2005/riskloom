from __future__ import annotations
import logging
import uuid
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.db.models import Portfolio, Holding, RiskReport, RiskLevel
from app.core.config import settings

logger = logging.getLogger(__name__)

@dataclass
class RiskResult:
    portfolio_id: str
    volatility: float | None = None
    var_95: float | None = None      # negative — represents $ loss
    var_99: float | None = None      # more negative than var_95
    sharpe_ratio: float | None = None
    beta: float | None = None
    max_drawdown: float | None = None  # negative fraction e.g. -0.23
    diversification_index: float | None = None  # 0-1
    risk_score: float | None = None   # 0-100
    risk_level: str | None = None     # LOW/MODERATE/HIGH/CRITICAL
    total_value: float = 0.0
    insufficient_data: bool = False

class RiskEngine:
    """
    Core analytics module for computing portfolio-level risk metrics.
    Calculates Volatility, VaR, Sharpe, Beta, Drawdown, and a custom Risk Score.
    """

    async def compute(self, portfolio_id: str | uuid.UUID, db: AsyncSession, market_service: Any) -> RiskResult:
        if isinstance(portfolio_id, str):
            try:
                portfolio_id = uuid.UUID(portfolio_id)
            except (ValueError, AttributeError):
                pass
        
        logger.info(f"Computing risk for portfolio {portfolio_id}")

        # STEP 1: Fetch all holdings for portfolio from DB
        stmt = select(Portfolio).where(Portfolio.portfolio_id == portfolio_id)
        result = await db.execute(stmt)
        portfolio = result.scalar_one_or_none()
        
        if not portfolio:
            logger.error(f"Portfolio {portfolio_id} not found")
            return RiskResult(portfolio_id=portfolio_id, insufficient_data=True)

        stmt_h = select(Holding).where(Holding.portfolio_id == portfolio_id)
        result_h = await db.execute(stmt_h)
        holdings = result_h.scalars().all()
        
        if not holdings:
            logger.warning(f"No holdings found for portfolio {portfolio_id}")
            return RiskResult(portfolio_id=portfolio_id, insufficient_data=True)

        # STEP 2: Compute total portfolio value and weights
        total_value = sum(float(h.quantity * h.avg_buy_price) for h in holdings)
        if total_value == 0:
            return RiskResult(portfolio_id=portfolio_id, total_value=0.0, insufficient_data=True)
            
        weights = {h.stock_symbol: (float(h.quantity * h.avg_buy_price) / total_value) for h in holdings}
        symbols = list(weights.keys())

        # STEP 3: Fetch historical data for each symbol
        history_dict = {}
        for symbol in symbols:
            try:
                # market_service.get_history returns a list of dicts or a DataFrame
                hist_data = await market_service.get_history(symbol, 252)
                if isinstance(hist_data, list):
                    df = pd.DataFrame(hist_data)
                    df['date'] = pd.to_datetime(df['date'])
                    df.set_index('date', inplace=True)
                else:
                    df = hist_data
                
                if 'close' in df.columns:
                    history_dict[symbol] = df['close'].pct_change().dropna()
                else:
                    logger.warning(f"No 'close' column for symbol {symbol}")
            except Exception as e:
                logger.error(f"Error fetching history for {symbol}: {str(e)}")

        # STEP 4: Build portfolio return series (weighted sum, aligned dates)
        if not history_dict:
            return RiskResult(portfolio_id=portfolio_id, total_value=total_value, insufficient_data=True)

        returns_df = pd.DataFrame(history_dict).dropna()
        if len(returns_df) < 60:
            logger.warning(f"Insufficient historical data for portfolio {portfolio_id} (len={len(returns_df)})")
            return RiskResult(portfolio_id=portfolio_id, total_value=total_value, insufficient_data=True)

        # Ensure weight array follows columns of returns_df
        weight_arr = np.array([weights.get(col, 0) for col in returns_df.columns])
        port_returns = (returns_df * weight_arr).sum(axis=1)

        # STEP 5: Compute all metrics
        volatility = float(port_returns.std() * np.sqrt(252))

        # VaR (Historical Simulation approach on the combined series)
        var_95 = float(port_returns.quantile(0.05) * total_value)
        var_99 = float(port_returns.quantile(0.01) * total_value)

        # Sharpe Ratio
        ann_return = float(port_returns.mean() * 252)
        if volatility > 0:
            sharpe_ratio = (ann_return - settings.RISK_FREE_RATE) / volatility
        else:
            sharpe_ratio = None

        # Beta Calculation
        benchmark_symbol = "^GSPC"  # S&P 500
        if portfolio.base_currency == "INR":
            benchmark_symbol = "^NSEI"  # Nifty 50
        
        try:
            bench_hist = await market_service.get_history(benchmark_symbol, 252)
            if isinstance(bench_hist, list):
                bench_df = pd.DataFrame(bench_hist)
                bench_df['date'] = pd.to_datetime(bench_df['date'])
                bench_df.set_index('date', inplace=True)
            else:
                bench_df = bench_hist
                
            bench_returns = bench_df['close'].pct_change().dropna()
            
            # Combine portfolio and benchmark returns for Beta
            aligned = pd.concat([port_returns, bench_returns], axis=1).dropna()
            if len(aligned) > 30:
                X = aligned.iloc[:, 1].values.reshape(-1, 1) # Benchmark returns
                y = aligned.iloc[:, 0].values               # Portfolio returns
                beta = float(LinearRegression().fit(X, y).coef_[0])
            else:
                beta = None
        except Exception as e:
            logger.error(f"Error computing beta: {str(e)}")
            beta = None

        # Max Drawdown
        cumulative = (1 + port_returns).cumprod()
        rolling_max = cumulative.cummax()
        drawdown = (cumulative - rolling_max) / rolling_max
        max_drawdown = float(drawdown.min())

        # Diversification Index (using HHI approach)
        hhi = float(np.sum(np.array(list(weights.values())) ** 2))
        n = len(weights)
        # Higher diversification = lower HHI. Scale by n/10 to penalize small portfolios
        diversification_index = float((1 - hhi) * min(n / 10.0, 1.0))

        # Risk Score (0-100)
        vol_score   = min(volatility / 0.50, 1.0) * 100
        var_score   = min(abs(var_95) / total_value / 0.10, 1.0) * 100
        beta_score  = min(abs(beta) / 2.0, 1.0) * 100 if beta is not None else 50.0
        isharp      = max(0, 1.0 - (sharpe_ratio / 3.0)) * 100 if sharpe_ratio is not None else 50.0
        
        risk_score  = round(0.30*vol_score + 0.30*var_score + 0.20*beta_score + 0.20*isharp, 2)
        
        if risk_score <= 30:
            risk_level = "LOW"
        elif risk_score <= 55:
            risk_level = "MODERATE"
        elif risk_score <= 75:
            risk_level = "HIGH"
        else:
            risk_level = "CRITICAL"

        # STEP 6: Save to DB — create new RiskReport
        try:
            report = RiskReport(
                portfolio_id=portfolio_id,
                volatility=volatility,
                sharpe_ratio=sharpe_ratio,
                beta=beta,
                var_95=var_95,
                var_99=var_99,
                max_drawdown=max_drawdown,
                diversification_index=diversification_index,
                risk_score=risk_score,
                risk_level=getattr(RiskLevel, risk_level)
            )
            db.add(report)
            await db.flush() # Flush instead of commit if managed by caller
        except Exception as e:
            logger.error(f"Error saving risk report: {str(e)}")

        # STEP 7: Return RiskResult
        return RiskResult(
            portfolio_id=portfolio_id,
            volatility=volatility,
            var_95=var_95,
            var_99=var_99,
            sharpe_ratio=sharpe_ratio,
            beta=beta,
            max_drawdown=max_drawdown,
            diversification_index=diversification_index,
            risk_score=risk_score,
            risk_level=risk_level,
            total_value=total_value
        )
