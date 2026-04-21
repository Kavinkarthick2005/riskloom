import pytest

@pytest.mark.asyncio
async def test_get_risk_status(test_client, mock_firebase):
    response = await test_client.get(
        "/api/risk/status/mock_task_id",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "PENDING"

@pytest.mark.asyncio
async def test_get_technicals(test_client, sample_portfolio, mock_firebase):
    response = await test_client.get(
        f"/api/risk/technicals/{sample_portfolio.portfolio_id}",
        headers={"Authorization": "Bearer test_token"}
    )
    # This might return 200 with empty list or technicals
    assert response.status_code == 200
