import sys
from unittest.mock import MagicMock, patch
# Mock weasyprint before other imports to prevent OSError on Windows environments without GObject/GTK
sys.modules["weasyprint"] = MagicMock()

import asyncio
import pytest
import pandas as pd
import numpy as np
from datetime import date, datetime
from typing import AsyncGenerator, Generator
from unittest.mock import MagicMock, patch
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.db.models import User, Portfolio, Holding, UserRole

# SQLite in-memory for testing
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest.fixture
def event_loop() -> Generator:
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
async def test_engine():
    """Create a shared engine for the test session."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()

@pytest.fixture
async def test_db(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Provides a transactional database session for each test."""
    connection = await test_engine.connect()
    transaction = await connection.begin()
    
    SessionLocal = async_sessionmaker(
        bind=connection,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with SessionLocal() as session:
        yield session
    
    await transaction.rollback()
    await connection.close()

@pytest.fixture
def mock_firebase():
    """Mocks Firebase Authentication token verification."""
    with patch("firebase_admin.auth.verify_id_token") as mock:
        mock.return_value = {
            "uid": "test_firebase_uid", 
            "email": "test@srmist.edu.in", 
            "name": "TestUser"
        }
        yield mock

@pytest.fixture(autouse=True)
def mock_celery_tasks():
    """Mocks Celery .delay() calls to avoid broker dependency during tests."""
    with patch("workers.tasks.run_risk_analysis.delay") as mock_risk:
        mock_risk.return_value = MagicMock(id="mock_risk_task_id")
        with patch("workers.tasks.generate_report_task.delay") as mock_report:
            mock_report.return_value = MagicMock(id="mock_report_task_id")
            yield (mock_risk, mock_report)

@pytest.fixture
async def test_client(test_db):
    """Provide a test client for the FastAPI application."""
    from app.main import app
    from app.db.session import get_db
    
    app.dependency_overrides[get_db] = lambda: test_db
    
    # Use ASGITransport instead of base app for AsyncClient
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
        
    app.dependency_overrides.clear()

@pytest.fixture
async def sample_user(test_db: AsyncSession) -> User:
    """Creates a test user in the database."""
    user = User(
        firebase_uid="test_firebase_uid",
        email="test@srmist.edu.in",
        username="TestUser",
        role=UserRole.INVESTOR
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user

@pytest.fixture
async def sample_portfolio(test_db: AsyncSession, sample_user: User) -> Portfolio:
    """Creates a test portfolio for the sample user."""
    portfolio = Portfolio(
        owner_id=sample_user.user_id,
        name="Test Portfolio",
        base_currency="USD"
    )
    test_db.add(portfolio)
    await test_db.commit()
    await test_db.refresh(portfolio)
    return portfolio

@pytest.fixture
async def sample_holdings(test_db: AsyncSession, sample_portfolio: Portfolio) -> list[Holding]:
    """Creates 3 sample holdings: AAPL, GOOGL, MSFT."""
    holdings = [
        Holding(
            portfolio_id=sample_portfolio.portfolio_id, 
            stock_symbol="AAPL", 
            quantity=10, 
            avg_buy_price=150, 
            purchase_date=date(2023, 1, 1)
        ),
        Holding(
            portfolio_id=sample_portfolio.portfolio_id, 
            stock_symbol="GOOGL", 
            quantity=5, 
            avg_buy_price=140, 
            purchase_date=date(2023, 1, 1)
        ),
        Holding(
            portfolio_id=sample_portfolio.portfolio_id, 
            stock_symbol="MSFT", 
            quantity=8, 
            avg_buy_price=380, 
            purchase_date=date(2023, 1, 1)
        ),
    ]
    test_db.add_all(holdings)
    await test_db.commit()
    return holdings

@pytest.fixture
def mock_price_df():
    """Generates 252 rows of mock price data (random walk)."""
    def _generate(symbol, periods=252):
        # Deterministic seed based on symbol
        np.random.seed(abs(hash(symbol)) % 2**31)
        dates = pd.date_range(end=datetime.now(), periods=periods)
        # Random walk starting from 100 + random[0, 300]
        start_price = 100 + np.random.rand() * 300
        returns = np.random.normal(0.0005, 0.015, periods)
        close_prices = start_price * np.exp(np.cumsum(returns))
        
        df = pd.DataFrame({
            "date": dates,
            "open": close_prices * (1 - 0.005 * np.random.rand(periods)),
            "high": close_prices * (1 + 0.01 * np.random.rand(periods)),
            "low": close_prices * (1 - 0.01 * np.random.rand(periods)),
            "close": close_prices,
            "volume": np.random.randint(100000, 1000000, periods)
        })
        return df
    return _generate
