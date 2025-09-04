#!/usr/bin/env python3
"""
Conversations API endpoints
Handles WhatsApp conversations and messages
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.security import get_current_active_user
from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.user import User
from app.models.conversation import Conversation, Message, ConversationStatus, MessageType, MessageDirection
from app.schemas.conversation import (
    ConversationResponse,
    ConversationCreate,
    ConversationUpdate,
    MessageResponse,
    MessageCreate,
    ConversationList,
    ConversationStats,
    MessageList
)
from app.services.conversation import ConversationService
from app.services.whatsapp import WhatsAppService
from app.services.ai import AIService

router = APIRouter()
settings = get_settings()
logger = get_logger(__name__)


@router.get("/", response_model=ConversationList)
async def get_conversations(
    status: Optional[ConversationStatus] = Query(None, description="Filter by conversation status"),
    search: Optional[str] = Query(None, description="Search by contact name or phone"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(10, ge=1, le=100, description="Number of records to return"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's conversations
    """
    try:
        conversation_service = ConversationService(db)
        conversations = await conversation_service.get_user_conversations(
            user_id=current_user.id,
            status=status,
            search=search,
            skip=skip,
            limit=limit
        )
        
        logger.info(f"Retrieved {len(conversations.conversations)} conversations for user {current_user.id}")
        return conversations
        
    except Exception as e:
        logger.error(f"Error retrieving conversations for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversations"
        )


@router.post("/", response_model=ConversationResponse)
async def create_conversation(
    conversation_data: ConversationCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new conversation
    """
    try:
        conversation_service = ConversationService(db)
        
        # Check if conversation already exists for this contact
        existing_conversation = await conversation_service.get_conversation_by_contact(
            user_id=current_user.id,
            contact_phone=conversation_data.contact_phone
        )
        
        if existing_conversation:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Conversation already exists for this contact"
            )
        
        # Create new conversation
        conversation = await conversation_service.create_conversation(
            user_id=current_user.id,
            conversation_data=conversation_data
        )
        
        logger.info(f"Created conversation {conversation.id} for user {current_user.id}")
        return conversation
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating conversation for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create conversation"
        )


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get specific conversation details
    """
    try:
        conversation_service = ConversationService(db)
        conversation = await conversation_service.get_conversation_by_id(
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        logger.info(f"Retrieved conversation {conversation_id} for user {current_user.id}")
        return conversation
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving conversation {conversation_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation"
        )


@router.put("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: int,
    conversation_update: ConversationUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update conversation settings
    """
    try:
        conversation_service = ConversationService(db)
        
        # Verify conversation ownership
        conversation = await conversation_service.get_conversation_by_id(
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Update conversation
        updated_conversation = await conversation_service.update_conversation(
            conversation_id=conversation_id,
            conversation_update=conversation_update
        )
        
        logger.info(f"Updated conversation {conversation_id} for user {current_user.id}")
        return updated_conversation
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating conversation {conversation_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update conversation"
        )


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete conversation
    """
    try:
        conversation_service = ConversationService(db)
        
        # Verify conversation ownership
        conversation = await conversation_service.get_conversation_by_id(
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Delete conversation
        success = await conversation_service.delete_conversation(conversation_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete conversation"
            )
        
        logger.info(f"Deleted conversation {conversation_id} for user {current_user.id}")
        return {"message": "Conversation deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting conversation {conversation_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete conversation"
        )


@router.get("/{conversation_id}/messages", response_model=MessageList)
async def get_conversation_messages(
    conversation_id: int,
    message_type: Optional[MessageType] = Query(None, description="Filter by message type"),
    direction: Optional[MessageDirection] = Query(None, description="Filter by message direction"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Number of records to return"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get messages for a conversation
    """
    try:
        conversation_service = ConversationService(db)
        
        # Verify conversation ownership
        conversation = await conversation_service.get_conversation_by_id(
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Get messages
        messages = await conversation_service.get_conversation_messages(
            conversation_id=conversation_id,
            message_type=message_type,
            direction=direction,
            skip=skip,
            limit=limit
        )
        
        logger.info(f"Retrieved {len(messages.messages)} messages for conversation {conversation_id}")
        return messages
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving messages for conversation {conversation_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve messages"
        )


@router.post("/{conversation_id}/messages", response_model=MessageResponse)
async def send_message(
    conversation_id: int,
    message_data: MessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Send a message in conversation
    """
    try:
        conversation_service = ConversationService(db)
        whatsapp_service = WhatsAppService()
        
        # Verify conversation ownership
        conversation = await conversation_service.get_conversation_by_id(
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Send message via WhatsApp
        whatsapp_message_id = await whatsapp_service.send_message(
            to=conversation.contact_phone,
            message_type=message_data.message_type,
            content=message_data.content,
            media_url=message_data.media_url
        )
        
        # Save message to database
        message = await conversation_service.create_message(
            conversation_id=conversation_id,
            message_data=message_data,
            whatsapp_message_id=whatsapp_message_id,
            direction=MessageDirection.OUTBOUND
        )
        
        logger.info(f"Sent message {message.id} in conversation {conversation_id}")
        return message
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending message in conversation {conversation_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send message"
        )


@router.post("/{conversation_id}/ai-reply")
async def generate_ai_reply(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate AI reply for conversation
    """
    try:
        conversation_service = ConversationService(db)
        ai_service = AIService(db)
        
        # Verify conversation ownership
        conversation = await conversation_service.get_conversation_by_id(
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Check if AI is enabled for this conversation
        if not conversation.ai_enabled:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="AI is not enabled for this conversation"
            )
        
        # Get recent messages for context
        recent_messages = await conversation_service.get_conversation_messages(
            conversation_id=conversation_id,
            limit=10
        )
        
        # Generate AI reply
        ai_reply = await ai_service.generate_reply(
            conversation=conversation,
            recent_messages=recent_messages.messages,
            user_id=current_user.id
        )
        
        logger.info(f"Generated AI reply for conversation {conversation_id}")
        return {"reply": ai_reply, "message": "AI reply generated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating AI reply for conversation {conversation_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate AI reply"
        )


@router.post("/{conversation_id}/toggle-ai")
async def toggle_ai(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Toggle AI auto-reply for conversation
    """
    try:
        conversation_service = ConversationService(db)
        
        # Verify conversation ownership
        conversation = await conversation_service.get_conversation_by_id(
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Toggle AI
        updated_conversation = await conversation_service.toggle_ai(
            conversation_id=conversation_id
        )
        
        status_text = "enabled" if updated_conversation.ai_enabled else "disabled"
        logger.info(f"AI {status_text} for conversation {conversation_id}")
        
        return {
            "message": f"AI auto-reply {status_text} successfully",
            "ai_enabled": updated_conversation.ai_enabled
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error toggling AI for conversation {conversation_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to toggle AI"
        )


@router.get("/stats/overview", response_model=ConversationStats)
async def get_conversation_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get conversation statistics for user
    """
    try:
        conversation_service = ConversationService(db)
        stats = await conversation_service.get_user_conversation_stats(current_user.id)
        
        logger.info(f"Retrieved conversation stats for user {current_user.id}")
        return stats
        
    except Exception as e:
        logger.error(f"Error retrieving conversation stats for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation statistics"
        )


# Admin endpoints
@router.get("/admin/all", response_model=ConversationList)
async def list_all_conversations(
    status: Optional[ConversationStatus] = Query(None, description="Filter by status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List all conversations (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        conversation_service = ConversationService(db)
        conversations = await conversation_service.list_all_conversations(
            status=status,
            skip=skip,
            limit=limit
        )
        
        logger.info(f"Listed all conversations by admin {current_user.id}")
        return conversations
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing all conversations: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list conversations"
        )


@router.get("/admin/stats", response_model=ConversationStats)
async def get_admin_conversation_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get global conversation statistics (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        conversation_service = ConversationService(db)
        stats = await conversation_service.get_global_conversation_stats()
        
        logger.info(f"Retrieved global conversation stats by admin {current_user.id}")
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving global conversation stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve global conversation statistics"
        )