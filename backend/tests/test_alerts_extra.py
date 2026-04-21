import pytest
import uuid

@pytest.mark.asyncio
async def test_mark_alert_as_read_404(test_client, mock_firebase):
    response = await test_client.put(
        f"/api/alerts/{uuid.uuid4()}/read",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_mark_all_alerts_as_read_204(test_client, sample_portfolio, mock_firebase):
    response = await test_client.put(
        f"/api/alerts/{sample_portfolio.portfolio_id}/read-all",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 204
