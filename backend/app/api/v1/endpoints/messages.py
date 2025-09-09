#!/usr/bin/env python3
"""
Message management endpoints
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import (
    get_db,
    get_current_active_user,
    get_current_superuser,
    get_logger,
    publish_event,
    EventType
    # cache_manager  # TODO: Implement cache_manager
)
from app.models import User, Message, Conversation
from app.schemas import (
    MessageResponse,
    MessageCreate,
    MessageUpdate,
    MessageListResponse,
    MessageStatsResponse,
    MessageSearchRequest,
    MessageSearchResponse,
    AIQueryResponse
)
from app.services import (
    MessageService,
    ConversationService,
    WhatsAppService,
    AIService,
    FileService
)
from app.core.exceptions import (
    RecordNotFoundError,
    ValidationError,
    AuthorizationError
)

# Initialize logger
logger = get_logger(__name__)

router = APIRouter()


@router.get("/", response_model=MessageListResponse)
async def get_messages(
    conversation_id: Optional[UUID] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    message_type: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user messages with filtering
    """
    try:
        messages, total = await MessageService.get_user_messages(
            db,
            user_id=current_user.id,
            conversation_id=conversation_id,
            skip=skip,
            limit=limit,
            message_type=message_type,
            date_from=date_from,
            date_to=date_to
        )
        
        return {
            "messages": messages,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Get messages error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve messages"
        )


@router.post("/", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    message_data: MessageCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Message:
    """
    Send a new message
    """
    try:
        # Verify conversation exists and user has access
        conversation = await ConversationService.get_by_id(db, message_data.conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        # Create message
        message = await MessageService.create(
            db,
            conversation_id=message_data.conversation_id,
            content=message_data.content,
            message_type="outgoing",
            sender="user",
            metadata=message_data.metadata
        )
        
        # Send via WhatsApp in background
        background_tasks.add_task(
            WhatsAppService.send_message,
            conversation.contact_phone,
            message_data.content,
            message.id,
            current_user.id
        )
        
        # Update conversation last activity
        await ConversationService.update_last_activity(db, message_data.conversation_id)
        
        # Publish message sent event
        await publish_event(
            EventType.MESSAGE_SENT,
            {
                "user_id": current_user.id,
                "conversation_id": message_data.conversation_id,
                "message_id": message.id,
                "content_length": len(message_data.content)
            },
            user_id=current_user.id
        )
        
        logger.info(f"Message sent: {current_user.email} - {message.id}")
        
        return message
        
    except Exception as e:
        logger.error(f"Send message error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/media", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_media_message(
    conversation_id: UUID,
    file: UploadFile = File(...),
    caption: Optional[str] = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Message:
    """
    Send a media message (image, video, audio, document)
    """
    try:
        # Verify conversation exists and user has access
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        # Upload file
        file_info = await FileService.upload_media(
            file,
            user_id=current_user.id,
            conversation_id=conversation_id
        )
        
        # Create message with media
        message = await MessageService.create(
            db,
            conversation_id=conversation_id,
            content=caption or "",
            message_type="outgoing",
            sender="user",
            media_url=file_info["url"],
            media_type=file_info["type"],
            metadata={
                "file_name": file.filename,
                "file_size": file_info["size"],
                "mime_type": file.content_type
            }
        )
        
        # Send via WhatsApp in background
        background_tasks.add_task(
            WhatsAppService.send_media_message,
            conversation.contact_phone,
            file_info["path"],
            file_info["type"],
            caption,
            message.id,
            current_user.id
        )
        
        # Update conversation last activity
        await ConversationService.update_last_activity(db, conversation_id)
        
        # Publish media message sent event
        await publish_event(
            EventType.MESSAGE_SENT,
            {
                "user_id": current_user.id,
                "conversation_id": conversation_id,
                "message_id": message.id,
                "media_type": file_info["type"],
                "file_size": file_info["size"]
            },
            user_id=current_user.id
        )
        
        logger.info(f"Media message sent: {current_user.email} - {message.id}")
        
        return message
        
    except Exception as e:
        logger.error(f"Send media message error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{message_id}", response_model=MessageResponse)
async def get_message(
    message_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Message:
    """
    Get message by ID
    """
    try:
        message = await MessageService.get_by_id(db, message_id)
        
        if not message:
            raise RecordNotFoundError("Message not found")
        
        # Verify user has access to this message's conversation
        conversation = await ConversationService.get_by_id(db, message.conversation_id)
        
        if not conversation or conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        return message
        
    except Exception as e:
        logger.error(f"Get message error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.put("/{message_id}", response_model=MessageResponse)
async def update_message(
    message_id: UUID,
    message_data: MessageUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Message:
    """
    Update message (limited fields)
    """
    try:
        message = await MessageService.get_by_id(db, message_id)
        
        if not message:
            raise RecordNotFoundError("Message not found")
        
        # Verify user has access to this message's conversation
        conversation = await ConversationService.get_by_id(db, message.conversation_id)
        
        if not conversation or conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        # Only allow updating certain fields
        allowed_fields = ["metadata", "is_read", "is_starred"]
        update_data = {k: v for k, v in message_data.dict(exclude_unset=True).items() if k in allowed_fields}
        
        if not update_data:
            raise ValidationError("No valid fields to update")
        
        updated_message = await MessageService.update(db, message_id, update_data)
        
        logger.info(f"Message updated: {current_user.email} - {message_id}")
        
        return updated_message
        
    except Exception as e:
        logger.error(f"Update message error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{message_id}")
async def delete_message(
    message_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete message (soft delete)
    """
    try:
        message = await MessageService.get_by_id(db, message_id)
        
        if not message:
            raise RecordNotFoundError("Message not found")
        
        # Verify user has access to this message's conversation
        conversation = await ConversationService.get_by_id(db, message.conversation_id)
        
        if not conversation or conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        # Soft delete message
        await MessageService.soft_delete(db, message_id)
        
        # Publish message deleted event
        await publish_event(
            EventType.MESSAGE_DELETED,
            {
                "user_id": current_user.id,
                "conversation_id": message.conversation_id,
                "message_id": message_id
            },
            user_id=current_user.id
        )
        
        logger.info(f"Message deleted: {current_user.email} - {message_id}")
        
        return {"message": "Message deleted successfully"}
        
    except Exception as e:
        logger.error(f"Delete message error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/search", response_model=MessageListResponse)
async def search_messages(
    search_data: MessageSearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Search messages
    """
    try:
        messages, total = await MessageService.search_messages(
            db,
            user_id=current_user.id,
            query=search_data.query,
            conversation_id=search_data.conversation_id,
            message_type=search_data.message_type,
            date_from=search_data.date_from,
            date_to=search_data.date_to,
            skip=search_data.skip,
            limit=search_data.limit
        )
        
        return {
            "messages": messages,
            "total": total,
            "skip": search_data.skip,
            "limit": search_data.limit,
            "query": search_data.query
        }
        
    except Exception as e:
        logger.error(f"Search messages error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search messages"
        )


@router.post("/{message_id}/ai-response", response_model=AIQueryResponse)
async def generate_ai_response(
    message_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Generate AI response to a message
    """
    try:
        message = await MessageService.get_by_id(db, message_id)
        
        if not message:
            raise RecordNotFoundError("Message not found")
        
        # Verify user has access to this message's conversation
        conversation = await ConversationService.get_by_id(db, message.conversation_id)
        
        if not conversation or conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        # Generate AI response in background
        background_tasks.add_task(
            AIService.generate_response,
            conversation.id,
            message.id,
            current_user.id
        )
        
        logger.info(f"AI response requested: {current_user.email} - {message_id}")
        
        return {
            "message": "AI response is being generated",
            "status": "processing"
        }
        
    except Exception as e:
        logger.error(f"Generate AI response error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/bulk-mark-read")
async def bulk_mark_read(
    message_ids: List[UUID],
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Mark multiple messages as read
    """
    try:
        if len(message_ids) > 100:
            raise ValidationError("Cannot mark more than 100 messages at once")
        
        # Verify all messages belong to user's conversations
        for message_id in message_ids:
            message = await MessageService.get_by_id(db, message_id)
            if message:
                conversation = await ConversationService.get_by_id(db, message.conversation_id)
                if not conversation or conversation.user_id != current_user.id:
                    raise AuthorizationError(f"Access denied for message {message_id}")
        
        # Mark messages as read
        updated_count = await MessageService.bulk_mark_read(db, message_ids)
        
        logger.info(f"Bulk mark read: {current_user.email} - {updated_count} messages")
        
        return {"message": f"{updated_count} messages marked as read"}
        
    except Exception as e:
        logger.error(f"Bulk mark read error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/stats", response_model=MessageStatsResponse)
async def get_message_stats(
    conversation_id: Optional[UUID] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get message statistics
    """
    try:
        stats = await MessageService.get_user_message_stats(
            db,
            user_id=current_user.id,
            conversation_id=conversation_id,
            date_from=date_from,
            date_to=date_to
        )
        
        return stats
        
    except Exception as e:
        logger.error(f"Get message stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve message statistics"
        )


@router.post("/webhook/whatsapp")
async def whatsapp_webhook(
    webhook_data: Dict[str, Any],
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Handle incoming WhatsApp messages (webhook)
    """
    try:
        # Process webhook in background
        background_tasks.add_task(
            WhatsAppService.process_incoming_message,
            webhook_data
        )
        
        logger.info(f"WhatsApp webhook received: {webhook_data.get('from', 'unknown')}")
        
        return {"status": "received"}
        
    except Exception as e:
        logger.error(f"WhatsApp webhook error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to process webhook"
        )


# Admin endpoints
@router.get("/admin/all", response_model=MessageListResponse)
async def get_all_messages(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    message_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get all messages (Admin only)
    """
    try:
        messages, total = await MessageService.get_all_messages(
            db,
            skip=skip,
            limit=limit,
            message_type=message_type
        )
        
        return {
            "messages": messages,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Get all messages error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve messages"
        )


@router.get("/admin/stats", response_model=MessageStatsResponse)
async def get_admin_message_stats(
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get global message statistics (Admin only)
    """
    try:
        stats = await MessageService.get_global_message_stats(
            db,
            date_from=date_from,
            date_to=date_to
        )
        
        return stats
        
    except Exception as e:
        logger.error(f"Get admin message stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve message statistics"
        )