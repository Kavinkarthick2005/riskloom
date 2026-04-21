import pytest
import uuid

@pytest.mark.asyncio
async def test_get_alert_configs(test_client, sample_portfolio, mock_firebase):
    response = await test_client.get(
        f"/api/alerts/config/{sample_portfolio.portfolio_id}",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_upsert_alert_configs(test_client, sample_portfolio, mock_firebase):
    response = await test_client.put(
        f"/api/alerts/config/{sample_portfolio.portfolio_id}",
        json=[{
            "alert_type": "VOLATILITY_SPIKE",
            "threshold_value": 0.25,
            "is_active": True
        }],
        headers={"Authorization": "Bearer test_token"}
    )
    if response.status_code != 200:
        print(f"DEBUG UPSERT: Status={response.status_code} Body={response.text}")
    assert response.status_code == 200

@pytest.mark.asyncio
async def test_get_alert_history(test_client, sample_portfolio, mock_firebase):
    response = await test_client.get(
        f"/api/alerts/{sample_portfolio.portfolio_id}",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200

@pytest.mark.asyncio
async def test_generate_report(test_client, sample_portfolio, mock_firebase):
    response = await test_client.post(
        f"/api/reports/generate/{sample_portfolio.portfolio_id}",
        json={"include_ai_narrative": False},
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 202

@pytest.mark.asyncio
async def test_list_reports(test_client, sample_portfolio, mock_firebase):
    response = await test_client.get(
        f"/api/reports/{sample_portfolio.portfolio_id}",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200
