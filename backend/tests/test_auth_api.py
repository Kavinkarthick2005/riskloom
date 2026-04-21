import pytest

@pytest.mark.asyncio
async def test_sync_user_200(test_client, mock_firebase):
    # This should create the user if not exists
    response = await test_client.post(
        "/api/auth/sync",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200
    assert response.json()["username"] == "TestUser"

@pytest.mark.asyncio
async def test_auth_me_200(test_client, sample_user, mock_firebase):
    response = await test_client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer test_token"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == sample_user.email
