import pytest
from fastapi import status


@pytest.mark.asyncio
async def test_register_user_success(client):
    """Тест успешной регистрации нового пользователя."""
    user_data = {
        "login": "newuser",
        "name": "John",
        "surname": "Doe",
        "password": "secretpassword",
        "role": "employee"
    }
    response = await client.post("/auth/register", json=user_data)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["login"] == user_data["login"]
    assert "hash_password" not in data


@pytest.mark.asyncio
async def test_register_user_duplicate_login(client, test_admin_user):
    """Тест попытки регистрации с уже существующим логином."""
    user_data = {
        "login": test_admin_user["user"].login,
        "name": "Some",
        "surname": "Body",
        "password": "anypassword",
        "role": "employee"
    }
    response = await client.post("/auth/register", json=user_data)
    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json()["detail"] == "Login already exists"


@pytest.mark.asyncio
async def test_login_success(client, test_admin_user):
    """Тест успешного входа в систему."""
    form_data = {
        "username": test_admin_user["user"].login,
        "password": "strong_password"
    }
    response = await client.post("/auth/token", data=form_data)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client, test_admin_user):
    """Тест входа с неверным паролем."""
    form_data = {
        "username": test_admin_user["user"].login,
        "password": "wrong_password"
    }
    response = await client.post("/auth/token", data=form_data)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED