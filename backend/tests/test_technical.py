import pytest
import pandas as pd
import numpy as np
from analytics.technical import TechnicalAnalyzer

def test_rsi_range(mock_price_df):
    analyzer = TechnicalAnalyzer()
    df = mock_price_df("AAPL")
    result = analyzer.compute("AAPL", df)
    assert 0 <= result.rsi <= 100

def test_rsi_overbought_signal():
    analyzer = TechnicalAnalyzer()
    # Monotonically rising prices
    prices = np.linspace(100, 200, 252)
    df = pd.DataFrame({
        "open": prices, "high": prices, "low": prices, "close": prices, "volume": 1000
    })
    result = analyzer.compute("TEST", df)
    # RSI > 70 for strong uptrend
    assert result.rsi > 70
    assert result.rsi_signal == "OVERBOUGHT"

def test_ema_bullish_signal():
    analyzer = TechnicalAnalyzer()
    # Uptrend
    prices = np.linspace(100, 300, 252)
    df = pd.DataFrame({
        "open": prices, "high": prices, "low": prices, "close": prices, "volume": 1000
    })
    result = analyzer.compute("TEST", df)
    # In an uptrend, close > EMA20 > EMA50
    assert result.ema20 > result.ema50
    assert result.ema_signal == "BULLISH"

def test_atr_positive(mock_price_df):
    analyzer = TechnicalAnalyzer()
    df = mock_price_df("AAPL")
    result = analyzer.compute("AAPL", df)
    assert result.atr > 0

def test_macd_histogram_formula(mock_price_df):
    analyzer = TechnicalAnalyzer()
    df = mock_price_df("AAPL")
    result = analyzer.compute("AAPL", df)
    # Formula: histogram = macd_line - signal_line
    expected = round(result.macd_line - result.signal_line, 6)
    assert round(result.macd_histogram, 6) == expected

def test_bb_above_upper():
    analyzer = TechnicalAnalyzer()
    # Constant prices then a huge spike
    prices = np.ones(252) * 100
    prices[-1] = 500 # Huge spike
    df = pd.DataFrame({
        "open": prices, "high": prices, "low": prices, "close": prices, "volume": 1000
    })
    result = analyzer.compute("TEST", df)
    assert result.bb_signal == "ABOVE_UPPER"
