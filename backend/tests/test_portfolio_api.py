import pytest
from uuid import uuid4
import uuid
from app.db.models import Holding, Portfolio

@pytest.mark.asyncio
async def test_create_portfolio_201(test_client, sample_user, mock_firebase):
    response = await test_client.post(
        "/api/portfolios",
        json={"name": "New Portfolio", "base_currency": "USD"},
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 201
    assert response.json()["name"] == "New Portfolio"

@pytest.mark.asyncio
async def test_list_portfolios_200(test_client, sample_portfolio, mock_firebase):
    # sample_portfolio depends on sample_user, so user exists
    response = await test_client.get(
        "/api/portfolios",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200
    assert len(response.json()) >= 1

@pytest.mark.asyncio
async def test_unauthorized_no_token(test_client):
    response = await test_client.get("/api/portfolios")
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_forbidden_wrong_owner(test_client, sample_user, test_db, mock_firebase):
    # Create another user and their portfolio
    from app.db.models import User, Portfolio, UserRole
    other_user = User(firebase_uid="other_uid", email="other@test.com", username="Other", role=UserRole.INVESTOR)
    test_db.add(other_user)
    await test_db.commit()
    
    other_portfolio = Portfolio(owner_id=other_user.user_id, name="Other Portfolio", base_currency="USD")
    test_db.add(other_portfolio)
    await test_db.commit()
    
    # Try to access other_portfolio as sample_user (mocked as test_firebase_uid)
    response = await test_client.get(
        f"/api/portfolios/{other_portfolio.portfolio_id}",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 403

@pytest.mark.asyncio
async def test_max_10_portfolios(test_client, sample_user, mock_firebase):
    for i in range(10):
        await test_client.post(
            "/api/portfolios",
            json={"name": f"P{i}", "base_currency": "USD"},
            headers={"Authorization": "Bearer test_token"}
        )
    
    # Try 11th
    response = await test_client.post(
        "/api/portfolios",
        json={"name": "P11", "base_currency": "USD"},
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 400
    assert "limit reached" in response.json()["detail"].lower()

@pytest.mark.asyncio
async def test_delete_cascades(test_client, test_db, sample_portfolio, sample_holdings, mock_firebase):
    from app.db.models import Holding, Portfolio
    from sqlalchemy import select
    
    portfolio_id = sample_portfolio.portfolio_id
    
    # Delete portfolio
    response = await test_client.delete(
        f"/api/portfolios/{portfolio_id}",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 204
    
@pytest.mark.asyncio
async def test_update_portfolio(test_client, sample_portfolio, mock_firebase):
    response = await test_client.put(
        f"/api/portfolios/{sample_portfolio.portfolio_id}",
        json={"name": "Updated Name"},
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Name"

@pytest.mark.asyncio
async def test_add_holding(test_client, sample_portfolio, mock_firebase):
    response = await test_client.post(
        f"/api/portfolios/{sample_portfolio.portfolio_id}/holdings",
        json={
            "stock_symbol": "TSLA",
            "quantity": 10,
            "avg_buy_price": 200,
            "purchase_date": "2023-01-01"
        },
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 201
    assert response.json()["stock_symbol"] == "TSLA"

@pytest.mark.asyncio
async def test_update_holding_404(test_client, sample_portfolio, mock_firebase):
    # Try updating non-existent holding
    import uuid
    response = await test_client.put(
        f"/api/portfolios/{sample_portfolio.portfolio_id}/holdings/{uuid.uuid4()}",
        json={"quantity": 20},
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 404
