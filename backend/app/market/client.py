import json
import asyncio
import numpy as np
import pandas as pd
import httpx
import yfinance as yf
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from app.core.config import settings
from app.market.cache import market_cache

class AlphaVantageClient:
    def __init__(self, api_key: str = settings.ALPHA_VANTAGE_API_KEY, mock: bool = settings.MOCK_MARKET_DATA):
        self.api_key = api_key
        self.mock = mock
        self.base_url = "https://www.alphavantage.co/query"

    def _generate_mock_history(self, symbol: str, days: int = 252) -> pd.DataFrame:
        np.random.seed(abs(hash(symbol)) % 2**31)
        base_price = np.random.uniform(50, 500)
        returns = np.random.normal(0.0005, 0.015, days)
        price_series = base_price * np.exp(np.cumsum(returns))
        
        dates = pd.date_range(end=datetime.now(timezone.utc), periods=days, freq='B')
        df = pd.DataFrame({
            'date': dates,
            'open': price_series * np.random.uniform(0.99, 1.01, days),
            'high': price_series * np.random.uniform(1.01, 1.03, days),
            'low': price_series * np.random.uniform(0.97, 0.99, days),
            'close': price_series,
            'volume': np.random.randint(100000, 10000000, days)
        })
        return df

    def _generate_mock_quote(self, symbol: str) -> Dict[str, Any]:
        np.random.seed(abs(hash(symbol)) % 2**31)
        price = np.random.uniform(50, 500)
        change = np.random.uniform(-5, 5)
        change_pct = (change / price) * 100
        return {
            "symbol": symbol.upper(),
            "price": round(price, 2),
            "change": round(change, 2),
            "change_pct": f"{round(change_pct, 2)}%",
            "volume": np.random.randint(1000000, 50000000),
            "name": f"{symbol.upper()} Corp (Mock)"
        }

    async def get_quote(self, symbol: str) -> Dict[str, Any]:
        if self.mock:
            return self._generate_mock_quote(symbol)
        
        params = {
            "function": "GLOBAL_QUOTE",
            "symbol": symbol,
            "apikey": self.api_key
        }
        async with httpx.AsyncClient() as client:
            response = await client.get(self.base_url, params=params)
            data = response.json()
            
            quote = data.get("Global Quote", {})
            if not quote:
                raise ValueError(f"No quote data found for {symbol}")
            
            return {
                "symbol": quote.get("01. symbol"),
                "price": float(quote.get("05. price", 0)),
                "change": float(quote.get("09. change", 0)),
                "change_pct": quote.get("10. change percent"),
                "volume": int(quote.get("06. volume", 0)),
                "name": symbol.upper()
            }

    async def get_history(self, symbol: str, days: int = 252) -> pd.DataFrame:
        if self.mock:
            return self._generate_mock_history(symbol, days)
        
        params = {
            "function": "TIME_SERIES_DAILY_ADJUSTED",
            "symbol": symbol,
            "outputsize": "full",
            "apikey": self.api_key
        }
        async with httpx.AsyncClient() as client:
            response = await client.get(self.base_url, params=params)
            data = response.json()
            
            ts = data.get("Time Series (Daily)", {})
            if not ts:
                raise ValueError(f"No history data found for {symbol}")
            
            df = pd.DataFrame.from_dict(ts, orient='index')
            df.index = pd.to_datetime(df.index)
            df = df.rename(columns={
                "1. open": "open",
                "2. high": "high",
                "3. low": "low",
                "4. close": "close",
                "6. volume": "volume"
            })
            df = df[["open", "high", "low", "close", "volume"]].astype(float)
            df = df.sort_index().tail(days)
            df.reset_index(inplace=True)
            df.rename(columns={"index": "date"}, inplace=True)
            return df

class YahooFinanceClient:
    async def get_quote(self, symbol: str) -> Dict[str, Any]:
        loop = asyncio.get_event_loop()
        ticker = yf.Ticker(symbol)
        # fast_info is a property, but usually accessed synchronously
        # We'll run it in a thread to keep it async-friendly
        info = await loop.run_in_executor(None, lambda: ticker.fast_info)
        
        return {
            "symbol": symbol.upper(),
            "price": info.last_price,
            "change": 0.0,  # yf fast_info doesn't easily give change directly
            "change_pct": "0.0%",
            "volume": info.last_volume,
            "name": symbol.upper()
        }

    async def get_history(self, symbol: str, days: int = 252) -> pd.DataFrame:
        loop = asyncio.get_event_loop()
        ticker = yf.Ticker(symbol)
        df = await loop.run_in_executor(None, lambda: ticker.history(period="1y"))
        
        df = df.reset_index()
        df = df.rename(columns={
            "Date": "date",
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Volume": "volume"
        })
        df = df[["date", "open", "high", "low", "close", "volume"]]
        return df.tail(days)

class MarketDataService:
    def __init__(self):
        self.av_client = AlphaVantageClient()
        self.yf_client = YahooFinanceClient()

    async def get_quote(self, symbol: str) -> Dict[str, Any]:
        symbol = symbol.upper()
        cache_key = f"quote:{symbol}"
        cached = await market_cache.get(cache_key)
        if cached:
            return cached
        
        try:
            quote = await self.av_client.get_quote(symbol)
        except Exception:
            try:
                quote = await self.yf_client.get_quote(symbol)
            except Exception as e:
                raise ValueError(f"Failed to fetch quote for {symbol}: {str(e)}")
        
        await market_cache.set(cache_key, quote, ttl_seconds=300)
        return quote

    async def get_history(self, symbol: str, days: int = 252) -> List[Dict[str, Any]]:
        symbol = symbol.upper()
        cache_key = f"hist:{symbol}:{days}"
        cached = await market_cache.get(cache_key)
        if cached:
            return cached
        
        try:
            df = await self.av_client.get_history(symbol, days)
        except Exception:
            try:
                df = await self.yf_client.get_history(symbol, days)
            except Exception as e:
                raise ValueError(f"Failed to fetch history for {symbol}: {str(e)}")
        
        # Convert date to string for JSON serialization
        df['date'] = df['date'].dt.strftime('%Y-%m-%d')
        result = df.to_dict(orient='records')
        await market_cache.set(cache_key, result, ttl_seconds=86400)
        return result

    async def get_batch_quotes(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        results = {}
        to_fetch = []
        
        for symbol in symbols:
            symbol = symbol.upper()
            cache_key = f"quote:{symbol}"
            cached = await market_cache.get(cache_key)
            if cached:
                results[symbol] = cached
            else:
                to_fetch.append(symbol)
        
        if to_fetch:
            # For simplicity, we fetch them sequentially here. 
            # In production, we'd use gather or a batch API if available.
            for symbol in to_fetch:
                try:
                    quote = await self.get_quote(symbol)
                    results[symbol] = quote
                except Exception:
                    results[symbol] = {"error": f"Could not fetch data for {symbol}"}
                    
        return results

    async def get_index_data(self, index: str) -> List[Dict[str, Any]]:
        index_map = {
            "sp500": "^GSPC",
            "nifty50": "^NSEI"
        }
        symbol = index_map.get(index.lower(), index)
        return await self.get_history(symbol)

# Global service instance
market_service = MarketDataService()
