import pytest

@pytest.mark.asyncio
async def test_get_quote_200(test_client, sample_user, mock_firebase):
    response = await test_client.get(
        "/api/market/quote/AAPL",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200

@pytest.mark.asyncio
async def test_get_history_200(test_client, sample_user, mock_firebase):
    response = await test_client.get(
        "/api/market/history/AAPL",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200

@pytest.mark.asyncio
async def test_market_status_200(test_client):
    response = await test_client.get("/api/market/status")
    assert response.status_code == 200
    assert "us_open" in response.json()

@pytest.mark.asyncio
async def test_analyse_trigger_202(test_client, sample_portfolio, sample_holdings, mock_firebase):
    # Need at least 2 holdings
    response = await test_client.post(
        f"/api/risk/analyse/{sample_portfolio.portfolio_id}",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 202
    assert "task_id" in response.json()

@pytest.mark.asyncio
async def test_get_risk_results(test_client, test_db, sample_portfolio, mock_firebase):
    from app.db.models import RiskReport, RiskLevel
    # Create a mock report
    report = RiskReport(
        portfolio_id=sample_portfolio.portfolio_id,
        risk_score=45.5,
        risk_level=RiskLevel.MODERATE,
        volatility=0.2
    )
    test_db.add(report)
    await test_db.commit()
    
    response = await test_client.get(
        f"/api/risk/results/{sample_portfolio.portfolio_id}",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200
    assert response.json()["risk_score"] == 45.5

@pytest.mark.asyncio
async def test_get_risk_history(test_client, sample_portfolio, mock_firebase):
    response = await test_client.get(
        f"/api/risk/history/{sample_portfolio.portfolio_id}",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)
