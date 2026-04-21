from __future__ import annotations
import logging
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.models import Holding

logger = logging.getLogger(__name__)

@dataclass
class TechResult:
    symbol: str
    rsi: float | None = None
    rsi_signal: str = "NEUTRAL"    # "OVERSOLD" / "NEUTRAL" / "OVERBOUGHT"
    ema20: float | None = None
    ema50: float | None = None
    ema_signal: str = "NEUTRAL"    # "BULLISH" / "NEUTRAL" / "BEARISH"
    atr: float | None = None
    macd_line: float | None = None
    signal_line: float | None = None
    macd_histogram: float | None = None
    macd_signal: str = "NEUTRAL"   # "BULLISH_CROSSOVER" / "BEARISH_CROSSOVER" / "NEUTRAL"
    bb_upper: float | None = None
    bb_middle: float | None = None
    bb_lower: float | None = None
    bb_signal: str = "NEUTRAL"     # "ABOVE_UPPER" / "ABOVE_MIDDLE" / "BELOW_MIDDLE" / "BELOW_LOWER"

class TechnicalAnalyzer:
    """
    Module for computing technical indicators (RSI, Moving Averages, ATR, MACD, BBands)
    using native pandas/numpy operations without external TA libraries.
    """

    def compute(self, symbol: str, df: pd.DataFrame) -> TechResult:
        """
        Computes a comprehensive set of technical indicators for a given stock symbol.
        Expects df with columns: ['open', 'high', 'low', 'close', 'volume'].
        """
        if df is None or len(df) < 50:
            logger.warning(f"Insufficient data for technical analysis of {symbol}")
            return TechResult(symbol=symbol)

        try:
            # Ensure columns are numeric
            for col in ['open', 'high', 'low', 'close', 'volume']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # Fill small gaps
            df = df.ffill()

            # 1. RSI (Relative Strength Index) - 14 period
            delta = df['close'].diff()
            gain = delta.clip(lower=0).rolling(14).mean()
            loss = (-delta.clip(upper=0)).rolling(14).mean()
            rs = gain / loss
            rsi_series = 100 - (100 / (1 + rs))
            rsi = float(rsi_series.iloc[-1])
            rsi_signal = "OVERSOLD" if rsi < 30 else "OVERBOUGHT" if rsi > 70 else "NEUTRAL"

            # 2. EMA (Exponential Moving Averages) - 20 & 50 period
            ema20_series = df['close'].ewm(span=20, adjust=False).mean()
            ema50_series = df['close'].ewm(span=50, adjust=False).mean()
            ema20 = float(ema20_series.iloc[-1])
            ema50 = float(ema50_series.iloc[-1])
            close_last = float(df['close'].iloc[-1])
            
            if close_last > ema20 > ema50:
                ema_signal = "BULLISH"
            elif close_last < ema20 < ema50:
                ema_signal = "BEARISH"
            else:
                ema_signal = "NEUTRAL"

            # 3. ATR (Average True Range) - 14 period
            hl = df['high'] - df['low']
            hpc = abs(df['high'] - df['close'].shift(1))
            lpc = abs(df['low'] - df['close'].shift(1))
            true_range = pd.concat([hl, hpc, lpc], axis=1).max(axis=1)
            atr = float(true_range.rolling(14).mean().iloc[-1])

            # 4. MACD (Moving Average Convergence Divergence) - (12, 26, 9)
            ema12 = df['close'].ewm(span=12, adjust=False).mean()
            ema26 = df['close'].ewm(span=26, adjust=False).mean()
            macd_s = ema12 - ema26
            signal_s = macd_s.ewm(span=9, adjust=False).mean()
            hist_s = macd_s - signal_s
            
            macd_line = float(macd_s.iloc[-1])
            signal_line = float(signal_s.iloc[-1])
            macd_histogram = float(hist_s.iloc[-1])
            
            # Crossover signals (current vs previous state)
            bull_x = macd_s.iloc[-1] > signal_s.iloc[-1] and macd_s.iloc[-2] <= signal_s.iloc[-2]
            bear_x = macd_s.iloc[-1] < signal_s.iloc[-1] and macd_s.iloc[-2] >= signal_s.iloc[-2]
            macd_signal = "BULLISH_CROSSOVER" if bull_x else "BEARISH_CROSSOVER" if bear_x else "NEUTRAL"

            # 5. Bollinger Bands - (20 period, 2 std deviations)
            mid = df['close'].rolling(20).mean()
            std = df['close'].rolling(20).std()
            bb_upper = float((mid + 2*std).iloc[-1])
            bb_middle = float(mid.iloc[-1])
            bb_lower = float((mid - 2*std).iloc[-1])
            
            if close_last > bb_upper:
                bb_signal = "ABOVE_UPPER"
            elif close_last > bb_middle:
                bb_signal = "ABOVE_MIDDLE"
            elif close_last < bb_lower:
                bb_signal = "BELOW_LOWER"
            else:
                bb_signal = "BELOW_MIDDLE"

            return TechResult(
                symbol=symbol,
                rsi=rsi,
                rsi_signal=rsi_signal,
                ema20=ema20,
                ema50=ema50,
                ema_signal=ema_signal,
                atr=atr,
                macd_line=macd_line,
                signal_line=signal_line,
                macd_histogram=macd_histogram,
                macd_signal=macd_signal,
                bb_upper=bb_upper,
                bb_middle=bb_middle,
                bb_lower=bb_lower,
                bb_signal=bb_signal
            )

        except Exception as e:
            logger.error(f"Failed analysis for {symbol}: {str(e)}")
            return TechResult(symbol=symbol)

    async def compute_for_portfolio(self, portfolio_id: str, db_session: AsyncSession, market_service: Any) -> List[TechResult]:
        """
        Batch analyzes all holdings within a specific portfolio.
        """
        stmt = select(Holding).where(Holding.portfolio_id == portfolio_id)
        result = await db_session.execute(stmt)
        holdings = result.scalars().all()
        results = []
        
        for h in holdings:
            try:
                hist_data = await market_service.get_history(h.stock_symbol, 252)
                # Convert list of dicts to DataFrame if needed
                if isinstance(hist_data, list):
                    df = pd.DataFrame(hist_data)
                else:
                    df = hist_data
                
                results.append(self.compute(h.stock_symbol, df))
            except Exception as e:
                logger.error(f"Error analyzing holding {h.stock_symbol}: {str(e)}")
                results.append(TechResult(symbol=h.stock_symbol))
                
        return results
