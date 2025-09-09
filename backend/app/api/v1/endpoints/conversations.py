#!/usr/bin/env python3
"""
Conversation management endpoints
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import (
    get_db,
    get_current_active_user,
    get_current_superuser,
    get_logger,
    publish_event,
    EventType,
    get_cache_manager
)
from app.models import User, Conversation
from app.schemas import (
    ConversationResponse,
    ConversationCreate,
    ConversationUpdate,
    ConversationListResponse,
    ConversationStatsResponse,
    ConversationExportResponse,
    MessageResponse
)
from app.services import (
    ConversationService,
    MessageService,
    WhatsAppService,
    AIService
)
from app.core.exceptions import (
    RecordNotFoundError,
    ValidationError,
    AuthorizationError
)

router = APIRouter()


@router.get("/", response_model=ConversationListResponse)
async def get_conversations(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    contact_name: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user conversations with filtering
    """
    try:
        conversations, total = await ConversationService.get_user_conversations(
            db,
            user_id=current_user.id,
            skip=skip,
            limit=limit,
            search=search,
            status=status,
            contact_name=contact_name,
            date_from=date_from,
            date_to=date_to
        )
        
        return {
            "conversations": conversations,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        get_logger().error(f"Get conversations error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversations"
        )


@router.post("/", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    conversation_data: ConversationCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Conversation:
    """
    Create new conversation
    """
    try:
        # Check if conversation already exists with this contact
        existing_conversation = await ConversationService.get_by_contact_phone(
            db, current_user.id, conversation_data.contact_phone
        )
        
        if existing_conversation:
            raise ValidationError("Conversation with this contact already exists")
        
        # Create conversation
        conversation = await ConversationService.create(
            db,
            user_id=current_user.id,
            contact_phone=conversation_data.contact_phone,
            contact_name=conversation_data.contact_name,
            ai_model=conversation_data.ai_model,
            system_prompt=conversation_data.system_prompt,
            settings=conversation_data.settings
        )
        
        # Initialize WhatsApp session in background
        background_tasks.add_task(
            WhatsAppService.initialize_conversation,
            conversation.id,
            current_user.id
        )
        
        # Publish conversation created event
        await publish_event(
            EventType.CONVERSATION_CREATED,
            {
                "user_id": current_user.id,
                "conversation_id": conversation.id,
                "contact_phone": conversation_data.contact_phone,
                "contact_name": conversation_data.contact_name
            },
            user_id=current_user.id
        )
        
        get_logger().info(f"Conversation created: {current_user.email} - {conversation_data.contact_phone}")
        
        return conversation
        
    except Exception as e:
        get_logger().error(f"Create conversation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Conversation:
    """
    Get conversation by ID
    """
    try:
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        # Update last accessed
        await ConversationService.update_last_accessed(db, conversation_id)
        
        return conversation
        
    except Exception as e:
        get_logger().error(f"Get conversation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.put("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: UUID,
    conversation_data: ConversationUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Conversation:
    """
    Update conversation
    """
    try:
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        updated_conversation = await ConversationService.update(
            db,
            conversation_id,
            conversation_data.dict(exclude_unset=True)
        )
        
        # Clear conversation cache
        # TODO: Implement cache manager
        # await cache_manager.delete(f"conversation:{conversation_id}")
        
        # Publish conversation updated event
        await publish_event(
            EventType.CONVERSATION_UPDATED,
            {
                "user_id": current_user.id,
                "conversation_id": conversation_id,
                "updated_fields": list(conversation_data.dict(exclude_unset=True).keys())
            },
            user_id=current_user.id
        )
        
        get_logger().info(f"Conversation updated: {current_user.email} - {conversation_id}")
        
        return updated_conversation
        
    except Exception as e:
        get_logger().error(f"Update conversation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete conversation
    """
    try:
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        # Soft delete conversation
        await ConversationService.soft_delete(db, conversation_id)
        
        # Clear conversation cache
        # TODO: Implement cache manager
        # await cache_manager.delete(f"conversation:{conversation_id}")
        
        # Publish conversation deleted event
        await publish_event(
            EventType.CONVERSATION_DELETED,
            {
                "user_id": current_user.id,
                "conversation_id": conversation_id,
                "contact_phone": conversation.contact_phone
            },
            user_id=current_user.id
        )
        
        get_logger().info(f"Conversation deleted: {current_user.email} - {conversation_id}")
        
        return {"message": "Conversation deleted successfully"}
        
    except Exception as e:
        get_logger().error(f"Delete conversation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_conversation_messages(
    conversation_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    """
    Get conversation messages
    """
    try:
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        messages = await MessageService.get_conversation_messages(
            db,
            conversation_id,
            skip=skip,
            limit=limit
        )
        
        return messages
        
    except Exception as e:
        get_logger().error(f"Get conversation messages error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.post("/{conversation_id}/start")
async def start_conversation(
    conversation_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Start/activate conversation
    """
    try:
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        if conversation.status == "active":
            return {"message": "Conversation is already active"}
        
        # Update conversation status
        await ConversationService.update_status(db, conversation_id, "active")
        
        # Initialize WhatsApp session
        background_tasks.add_task(
            WhatsAppService.start_conversation,
            conversation_id,
            current_user.id
        )
        
        # Publish conversation started event
        await publish_event(
            EventType.CONVERSATION_STARTED,
            {
                "user_id": current_user.id,
                "conversation_id": conversation_id,
                "contact_phone": conversation.contact_phone
            },
            user_id=current_user.id
        )
        
        get_logger().info(f"Conversation started: {current_user.email} - {conversation_id}")
        
        return {"message": "Conversation started successfully"}
        
    except Exception as e:
        get_logger().error(f"Start conversation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{conversation_id}/stop")
async def stop_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Stop/pause conversation
    """
    try:
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        if conversation.status == "paused":
            return {"message": "Conversation is already paused"}
        
        # Update conversation status
        await ConversationService.update_status(db, conversation_id, "paused")
        
        # Stop WhatsApp session
        await WhatsAppService.stop_conversation(conversation_id)
        
        # Publish conversation stopped event
        await publish_event(
            EventType.CONVERSATION_STOPPED,
            {
                "user_id": current_user.id,
                "conversation_id": conversation_id,
                "contact_phone": conversation.contact_phone
            },
            user_id=current_user.id
        )
        
        get_logger().info(f"Conversation stopped: {current_user.email} - {conversation_id}")
        
        return {"message": "Conversation stopped successfully"}
        
    except Exception as e:
        get_logger().error(f"Stop conversation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{conversation_id}/stats", response_model=ConversationStatsResponse)
async def get_conversation_stats(
    conversation_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get conversation statistics
    """
    try:
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        stats = await ConversationService.get_conversation_stats(db, conversation_id)
        
        return stats
        
    except Exception as e:
        get_logger().error(f"Get conversation stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation statistics"
        )


@router.post("/{conversation_id}/export", response_model=ConversationExportResponse)
async def export_conversation(
    conversation_id: UUID,
    background_tasks: BackgroundTasks,
    format: str = Query("json", regex="^(json|csv|txt)$"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Export conversation data
    """
    try:
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        # Generate export in background
        export_task = await ConversationService.create_export_task(
            db,
            conversation_id,
            format,
            current_user.id
        )
        
        background_tasks.add_task(
            ConversationService.process_export,
            export_task.id,
            conversation_id,
            format
        )
        
        get_logger().info(f"Conversation export requested: {current_user.email} - {conversation_id}")
        
        return {
            "export_id": export_task.id,
            "status": "processing",
            "message": "Export is being processed. You will be notified when ready."
        }
        
    except Exception as e:
        get_logger().error(f"Export conversation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{conversation_id}/archive")
async def archive_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Archive conversation
    """
    try:
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        await ConversationService.archive(db, conversation_id)
        
        # Clear conversation cache
        await get_cache_manager().delete(f"conversation:{conversation_id}")
        
        get_logger().info(f"Conversation archived: {current_user.email} - {conversation_id}")
        
        return {"message": "Conversation archived successfully"}
        
    except Exception as e:
        get_logger().error(f"Archive conversation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{conversation_id}/unarchive")
async def unarchive_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Unarchive conversation
    """
    try:
        conversation = await ConversationService.get_by_id(db, conversation_id)
        
        if not conversation:
            raise RecordNotFoundError("Conversation not found")
        
        if conversation.user_id != current_user.id:
            raise AuthorizationError("Access denied")
        
        await ConversationService.unarchive(db, conversation_id)
        
        # Clear conversation cache
        await get_cache_manager().delete(f"conversation:{conversation_id}")
        
        get_logger().info(f"Conversation unarchived: {current_user.email} - {conversation_id}")
        
        return {"message": "Conversation unarchived successfully"}
        
    except Exception as e:
        get_logger().error(f"Unarchive conversation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# Admin endpoints
@router.get("/admin/all", response_model=ConversationListResponse)
async def get_all_conversations(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get all conversations (Admin only)
    """
    try:
        conversations, total = await ConversationService.get_all_conversations(
            db,
            skip=skip,
            limit=limit,
            status=status
        )
        
        return {
            "conversations": conversations,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        get_logger().error(f"Get all conversations error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversations"
        )