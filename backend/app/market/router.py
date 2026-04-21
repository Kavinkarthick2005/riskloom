from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any
from datetime import datetime, time, timezone
# Removed pytz import as it's not in requirements.txt

from app.auth.middleware import get_current_user
from app.db.models import User
from app.market.client import market_service

router = APIRouter(prefix="/market", tags=["Market Data"])

@router.get("/quote/{symbol}")
async def get_quote(
    symbol: str,
    current_user: User = Depends(get_current_user)
):
    """
    Returns the current price and quote for a given ticker symbol.
    """
    try:
        quote = await market_service.get_quote(symbol)
        return quote
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/history/{symbol}")
async def get_history(
    symbol: str,
    current_user: User = Depends(get_current_user)
):
    """
    Returns 252-day OHLCV history for a given ticker symbol.
    """
    try:
        history = await market_service.get_history(symbol)
        return history
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/index/{index}")
async def get_index(
    index: str,
    current_user: User = Depends(get_current_user)
):
    """
    Returns market index data (sp500 or nifty50).
    """
    try:
        data = await market_service.get_index_data(index)
        return data
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/status")
async def get_market_status():
    """
    Returns the open/closed status of US and Indian markets based on UTC time.
    US market: 14:30-21:00 UTC Mon-Fri
    India: 03:45-10:00 UTC Mon-Fri
    """
    now_utc = datetime.now(timezone.utc)
    weekday = now_utc.weekday()  # 0 is Monday, 6 is Sunday
    
    is_weekday = weekday < 5
    
    # US Market (14:30 - 21:00 UTC)
    us_open = False
    if is_weekday:
        start_us = time(14, 30)
        end_us = time(21, 0)
        if start_us <= now_utc.time() <= end_us:
            us_open = True
            
    # India Market (03:45 - 10:00 UTC)
    india_open = False
    if is_weekday:
        start_in = time(3, 45)
        end_in = time(10, 0)
        if start_in <= now_utc.time() <= end_in:
            india_open = True
            
    return {
        "us_open": us_open,
        "india_open": india_open,
        "current_time_utc": now_utc.isoformat(),
        "is_weekday": is_weekday
    }
