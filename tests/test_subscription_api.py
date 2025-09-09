import pytest
from httpx import AsyncClient
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.subscription import Subscription
from app.core.security import get_password_hash
from datetime import datetime, timedelta


class TestSubscriptionAPI:
    """Test cases for Subscription API endpoints."""

    @pytest.fixture
    def setup_test_user(self, db_session: Session, test_user_data: dict):
        """Create a test user in the database."""
        user = User(
            email=test_user_data["email"],
            full_name=test_user_data["full_name"],
            hashed_password=get_password_hash(test_user_data["password"]),
            phone=test_user_data["phone"]
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    @pytest.mark.asyncio
    async def test_create_subscription_success(self, client: AsyncClient, auth_headers: dict, test_subscription_data: dict, setup_test_user):
        """Test successful subscription creation."""
        response = await client.post("/api/v1/subscriptions/", json=test_subscription_data, headers=auth_headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["subscription"]["plan_name"] == test_subscription_data["plan_name"]
        assert data["subscription"]["price"] == test_subscription_data["price"]
        assert data["subscription"]["billing_cycle"] == test_subscription_data["billing_cycle"]
        assert data["subscription"]["status"] == "active"
        assert "subscription_id" in data["subscription"]

    @pytest.mark.asyncio
    async def test_create_subscription_invalid_plan(self, client: AsyncClient, auth_headers: dict, test_subscription_data: dict, setup_test_user):
        """Test subscription creation with invalid plan."""
        test_subscription_data["plan_name"] = "invalid_plan"
        
        response = await client.post("/api/v1/subscriptions/", json=test_subscription_data, headers=auth_headers)
        
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_subscription_negative_price(self, client: AsyncClient, auth_headers: dict, test_subscription_data: dict, setup_test_user):
        """Test subscription creation with negative price."""
        test_subscription_data["price"] = -10.0
        
        response = await client.post("/api/v1/subscriptions/", json=test_subscription_data, headers=auth_headers)
        
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_user_subscriptions_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful retrieval of user subscriptions."""
        user = setup_test_user
        
        # Create test subscriptions
        subscriptions = [
            Subscription(
                user_id=user.id,
                plan_name="basic",
                price=29.99,
                billing_cycle="monthly",
                status="active",
                features=["whatsapp_integration", "ai_responses"],
                start_date=datetime.utcnow(),
                end_date=datetime.utcnow() + timedelta(days=30)
            ),
            Subscription(
                user_id=user.id,
                plan_name="premium",
                price=99.99,
                billing_cycle="monthly",
                status="cancelled",
                features=["whatsapp_integration", "ai_responses", "analytics"],
                start_date=datetime.utcnow() - timedelta(days=60),
                end_date=datetime.utcnow() - timedelta(days=30)
            )
        ]
        
        for subscription in subscriptions:
            db_session.add(subscription)
        db_session.commit()
        
        response = await client.get("/api/v1/subscriptions/", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["subscriptions"]) == 2
        assert "total" in data
        assert "page" in data
        assert "per_page" in data

    @pytest.mark.asyncio
    async def test_get_active_subscription_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful retrieval of active subscription."""
        user = setup_test_user
        
        # Create active subscription
        subscription = Subscription(
            user_id=user.id,
            plan_name="basic",
            price=29.99,
            billing_cycle="monthly",
            status="active",
            features=["whatsapp_integration", "ai_responses"],
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=30)
        )
        db_session.add(subscription)
        db_session.commit()
        db_session.refresh(subscription)
        
        response = await client.get("/api/v1/subscriptions/active", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["subscription"]["status"] == "active"
        assert data["subscription"]["plan_name"] == "basic"

    @pytest.mark.asyncio
    async def test_get_active_subscription_not_found(self, client: AsyncClient, auth_headers: dict, setup_test_user):
        """Test retrieval of active subscription when none exists."""
        response = await client.get("/api/v1/subscriptions/active", headers=auth_headers)
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "no active subscription" in data["detail"].lower()

    @pytest.mark.asyncio
    async def test_get_subscription_by_id_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful retrieval of specific subscription."""
        user = setup_test_user
        subscription = Subscription(
            user_id=user.id,
            plan_name="basic",
            price=29.99,
            billing_cycle="monthly",
            status="active",
            features=["whatsapp_integration", "ai_responses"],
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=30)
        )
        db_session.add(subscription)
        db_session.commit()
        db_session.refresh(subscription)
        
        response = await client.get(f"/api/v1/subscriptions/{subscription.id}", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["subscription"]["id"] == subscription.id
        assert data["subscription"]["plan_name"] == "basic"

    @pytest.mark.asyncio
    async def test_get_subscription_not_found(self, client: AsyncClient, auth_headers: dict, setup_test_user):
        """Test retrieval of non-existent subscription."""
        response = await client.get("/api/v1/subscriptions/999999", headers=auth_headers)
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["detail"].lower()

    @pytest.mark.asyncio
    async def test_update_subscription_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful subscription update."""
        user = setup_test_user
        subscription = Subscription(
            user_id=user.id,
            plan_name="basic",
            price=29.99,
            billing_cycle="monthly",
            status="active",
            features=["whatsapp_integration", "ai_responses"],
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=30)
        )
        db_session.add(subscription)
        db_session.commit()
        db_session.refresh(subscription)
        
        update_data = {
            "plan_name": "premium",
            "price": 99.99,
            "features": ["whatsapp_integration", "ai_responses", "analytics"]
        }
        
        response = await client.put(f"/api/v1/subscriptions/{subscription.id}", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["subscription"]["plan_name"] == "premium"
        assert data["subscription"]["price"] == 99.99
        assert "analytics" in data["subscription"]["features"]

    @pytest.mark.asyncio
    async def test_cancel_subscription_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful subscription cancellation."""
        user = setup_test_user
        subscription = Subscription(
            user_id=user.id,
            plan_name="basic",
            price=29.99,
            billing_cycle="monthly",
            status="active",
            features=["whatsapp_integration", "ai_responses"],
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=30)
        )
        db_session.add(subscription)
        db_session.commit()
        db_session.refresh(subscription)
        
        response = await client.post(f"/api/v1/subscriptions/{subscription.id}/cancel", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["subscription"]["status"] == "cancelled"
        assert "cancelled" in data["message"].lower()

    @pytest.mark.asyncio
    async def test_reactivate_subscription_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful subscription reactivation."""
        user = setup_test_user
        subscription = Subscription(
            user_id=user.id,
            plan_name="basic",
            price=29.99,
            billing_cycle="monthly",
            status="cancelled",
            features=["whatsapp_integration", "ai_responses"],
            start_date=datetime.utcnow() - timedelta(days=30),
            end_date=datetime.utcnow()
        )
        db_session.add(subscription)
        db_session.commit()
        db_session.refresh(subscription)
        
        response = await client.post(f"/api/v1/subscriptions/{subscription.id}/reactivate", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["subscription"]["status"] == "active"
        assert "reactivated" in data["message"].lower()

    @pytest.mark.asyncio
    async def test_get_subscription_usage_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful retrieval of subscription usage."""
        user = setup_test_user
        subscription = Subscription(
            user_id=user.id,
            plan_name="basic",
            price=29.99,
            billing_cycle="monthly",
            status="active",
            features=["whatsapp_integration", "ai_responses"],
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=30)
        )
        db_session.add(subscription)
        db_session.commit()
        db_session.refresh(subscription)
        
        response = await client.get(f"/api/v1/subscriptions/{subscription.id}/usage", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "usage" in data
        assert "limits" in data
        assert "remaining" in data

    @pytest.mark.asyncio
    async def test_get_available_plans_success(self, client: AsyncClient):
        """Test successful retrieval of available subscription plans."""
        response = await client.get("/api/v1/subscriptions/plans")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "plans" in data
        assert len(data["plans"]) > 0
        
        # Check plan structure
        plan = data["plans"][0]
        assert "name" in plan
        assert "price" in plan
        assert "features" in plan
        assert "billing_cycles" in plan

    @pytest.mark.asyncio
    async def test_unauthorized_subscription_access(self, client: AsyncClient):
        """Test accessing subscriptions without authentication."""
        response = await client.get("/api/v1/subscriptions/")
        
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False

    @pytest.mark.asyncio
    async def test_subscription_access_different_user(self, client: AsyncClient, auth_headers: dict, db_session: Session, test_user_data: dict):
        """Test accessing subscription belonging to different user."""
        # Create another user
        other_user = User(
            email="other@example.com",
            full_name="Other User",
            hashed_password=get_password_hash("password123"),
            phone="+9876543210"
        )
        db_session.add(other_user)
        db_session.commit()
        db_session.refresh(other_user)
        
        # Create subscription for other user
        subscription = Subscription(
            user_id=other_user.id,
            plan_name="basic",
            price=29.99,
            billing_cycle="monthly",
            status="active",
            features=["whatsapp_integration", "ai_responses"],
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=30)
        )
        db_session.add(subscription)
        db_session.commit()
        db_session.refresh(subscription)
        
        # Try to access other user's subscription
        response = await client.get(f"/api/v1/subscriptions/{subscription.id}", headers=auth_headers)
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False