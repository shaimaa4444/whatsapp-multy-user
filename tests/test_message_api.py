import pytest
from httpx import AsyncClient
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.message import Message
from app.core.security import get_password_hash
from datetime import datetime


class TestMessageAPI:
    """Test cases for Message API endpoints."""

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
    async def test_send_message_success(self, client: AsyncClient, auth_headers: dict, test_message_data: dict, setup_test_user):
        """Test successful message sending."""
        response = await client.post("/api/v1/messages/send", json=test_message_data, headers=auth_headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["message"]["phone_number"] == test_message_data["phone_number"]
        assert data["message"]["message_content"] == test_message_data["message_content"]
        assert data["message"]["direction"] == "outbound"
        assert "message_id" in data["message"]

    @pytest.mark.asyncio
    async def test_send_message_invalid_phone(self, client: AsyncClient, auth_headers: dict, test_message_data: dict, setup_test_user):
        """Test sending message with invalid phone number."""
        test_message_data["phone_number"] = "invalid_phone"
        
        response = await client.post("/api/v1/messages/send", json=test_message_data, headers=auth_headers)
        
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_send_message_empty_content(self, client: AsyncClient, auth_headers: dict, test_message_data: dict, setup_test_user):
        """Test sending message with empty content."""
        test_message_data["message_content"] = ""
        
        response = await client.post("/api/v1/messages/send", json=test_message_data, headers=auth_headers)
        
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_messages_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful retrieval of messages."""
        # Create test messages
        user = setup_test_user
        messages = [
            Message(
                user_id=user.id,
                phone_number="+1234567890",
                message_content="Test message 1",
                message_type="text",
                direction="outbound",
                status="sent",
                created_at=datetime.utcnow()
            ),
            Message(
                user_id=user.id,
                phone_number="+1234567891",
                message_content="Test message 2",
                message_type="text",
                direction="inbound",
                status="delivered",
                created_at=datetime.utcnow()
            )
        ]
        
        for message in messages:
            db_session.add(message)
        db_session.commit()
        
        response = await client.get("/api/v1/messages/", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["messages"]) == 2
        assert "total" in data
        assert "page" in data
        assert "per_page" in data

    @pytest.mark.asyncio
    async def test_get_messages_with_pagination(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test message retrieval with pagination."""
        user = setup_test_user
        
        # Create multiple test messages
        for i in range(15):
            message = Message(
                user_id=user.id,
                phone_number=f"+123456789{i}",
                message_content=f"Test message {i}",
                message_type="text",
                direction="outbound",
                status="sent",
                created_at=datetime.utcnow()
            )
            db_session.add(message)
        db_session.commit()
        
        # Test first page
        response = await client.get("/api/v1/messages/?page=1&per_page=10", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["messages"]) == 10
        assert data["page"] == 1
        assert data["per_page"] == 10
        assert data["total"] == 15

    @pytest.mark.asyncio
    async def test_get_message_by_id_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful retrieval of specific message."""
        user = setup_test_user
        message = Message(
            user_id=user.id,
            phone_number="+1234567890",
            message_content="Test message",
            message_type="text",
            direction="outbound",
            status="sent",
            created_at=datetime.utcnow()
        )
        db_session.add(message)
        db_session.commit()
        db_session.refresh(message)
        
        response = await client.get(f"/api/v1/messages/{message.id}", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"]["id"] == message.id
        assert data["message"]["message_content"] == "Test message"

    @pytest.mark.asyncio
    async def test_get_message_not_found(self, client: AsyncClient, auth_headers: dict, setup_test_user):
        """Test retrieval of non-existent message."""
        response = await client.get("/api/v1/messages/999999", headers=auth_headers)
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["detail"].lower()

    @pytest.mark.asyncio
    async def test_get_messages_by_phone_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful retrieval of messages by phone number."""
        user = setup_test_user
        phone_number = "+1234567890"
        
        # Create messages for specific phone number
        for i in range(3):
            message = Message(
                user_id=user.id,
                phone_number=phone_number,
                message_content=f"Test message {i}",
                message_type="text",
                direction="outbound" if i % 2 == 0 else "inbound",
                status="sent",
                created_at=datetime.utcnow()
            )
            db_session.add(message)
        
        # Create message for different phone number
        other_message = Message(
            user_id=user.id,
            phone_number="+9876543210",
            message_content="Other message",
            message_type="text",
            direction="outbound",
            status="sent",
            created_at=datetime.utcnow()
        )
        db_session.add(other_message)
        db_session.commit()
        
        response = await client.get(f"/api/v1/messages/phone/{phone_number.replace('+', '%2B')}", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["messages"]) == 3
        for message in data["messages"]:
            assert message["phone_number"] == phone_number

    @pytest.mark.asyncio
    async def test_update_message_status_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful message status update."""
        user = setup_test_user
        message = Message(
            user_id=user.id,
            phone_number="+1234567890",
            message_content="Test message",
            message_type="text",
            direction="outbound",
            status="sent",
            created_at=datetime.utcnow()
        )
        db_session.add(message)
        db_session.commit()
        db_session.refresh(message)
        
        update_data = {"status": "delivered"}
        response = await client.put(f"/api/v1/messages/{message.id}/status", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"]["status"] == "delivered"

    @pytest.mark.asyncio
    async def test_delete_message_success(self, client: AsyncClient, auth_headers: dict, setup_test_user, db_session: Session):
        """Test successful message deletion."""
        user = setup_test_user
        message = Message(
            user_id=user.id,
            phone_number="+1234567890",
            message_content="Test message",
            message_type="text",
            direction="outbound",
            status="sent",
            created_at=datetime.utcnow()
        )
        db_session.add(message)
        db_session.commit()
        db_session.refresh(message)
        
        response = await client.delete(f"/api/v1/messages/{message.id}", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "deleted" in data["message"].lower()

    @pytest.mark.asyncio
    async def test_unauthorized_message_access(self, client: AsyncClient):
        """Test accessing messages without authentication."""
        response = await client.get("/api/v1/messages/")
        
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False