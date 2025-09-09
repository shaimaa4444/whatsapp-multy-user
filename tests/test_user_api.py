import pytest
from httpx import AsyncClient
from sqlalchemy.orm import Session
from app.models.user import User
from app.core.security import get_password_hash


class TestUserAPI:
    """Test cases for User API endpoints."""

    @pytest.mark.asyncio
    async def test_create_user_success(self, client: AsyncClient, test_user_data: dict):
        """Test successful user creation."""
        response = await client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["user"]["email"] == test_user_data["email"]
        assert data["user"]["full_name"] == test_user_data["full_name"]
        assert "access_token" in data
        assert "token_type" in data

    @pytest.mark.asyncio
    async def test_create_user_duplicate_email(self, client: AsyncClient, test_user_data: dict, db_session: Session):
        """Test user creation with duplicate email."""
        # Create user first
        user = User(
            email=test_user_data["email"],
            full_name=test_user_data["full_name"],
            hashed_password=get_password_hash(test_user_data["password"]),
            phone=test_user_data["phone"]
        )
        db_session.add(user)
        db_session.commit()
        
        # Try to create duplicate
        response = await client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert "already registered" in data["detail"].lower()

    @pytest.mark.asyncio
    async def test_create_user_invalid_email(self, client: AsyncClient, test_user_data: dict):
        """Test user creation with invalid email."""
        test_user_data["email"] = "invalid-email"
        
        response = await client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient, test_user_data: dict, db_session: Session):
        """Test successful user login."""
        # Create user first
        user = User(
            email=test_user_data["email"],
            full_name=test_user_data["full_name"],
            hashed_password=get_password_hash(test_user_data["password"]),
            phone=test_user_data["phone"]
        )
        db_session.add(user)
        db_session.commit()
        
        # Login
        login_data = {
            "email": test_user_data["email"],
            "password": test_user_data["password"]
        }
        response = await client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data
        assert "token_type" in data
        assert data["user"]["email"] == test_user_data["email"]

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client: AsyncClient, test_user_data: dict):
        """Test login with invalid credentials."""
        login_data = {
            "email": test_user_data["email"],
            "password": "wrongpassword"
        }
        response = await client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False
        assert "incorrect" in data["detail"].lower()

    @pytest.mark.asyncio
    async def test_validate_token_success(self, client: AsyncClient, auth_headers: dict):
        """Test successful token validation."""
        response = await client.post("/api/v1/auth/validate-token", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "user" in data
        assert "token_info" in data

    @pytest.mark.asyncio
    async def test_validate_token_invalid(self, client: AsyncClient):
        """Test token validation with invalid token."""
        headers = {"Authorization": "Bearer invalid_token"}
        response = await client.post("/api/v1/auth/validate-token", headers=headers)
        
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False

    @pytest.mark.asyncio
    async def test_get_current_user(self, client: AsyncClient, auth_headers: dict):
        """Test getting current user profile."""
        response = await client.get("/api/v1/users/me", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "user" in data
        assert data["user"]["email"] == "test@example.com"

    @pytest.mark.asyncio
    async def test_update_user_profile(self, client: AsyncClient, auth_headers: dict):
        """Test updating user profile."""
        update_data = {
            "full_name": "Updated Test User",
            "phone": "+9876543210"
        }
        
        response = await client.put("/api/v1/users/me", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["user"]["full_name"] == update_data["full_name"]
        assert data["user"]["phone"] == update_data["phone"]

    @pytest.mark.asyncio
    async def test_logout_success(self, client: AsyncClient, auth_headers: dict):
        """Test successful logout."""
        response = await client.post("/api/v1/auth/logout", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "logged out" in data["message"].lower()

    @pytest.mark.asyncio
    async def test_unauthorized_access(self, client: AsyncClient):
        """Test accessing protected endpoint without token."""
        response = await client.get("/api/v1/users/me")
        
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False