from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, UploadFile, File
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime, timedelta

from ..database import get_db
from ..models.user import User
from ..models.conversation import Conversation
from ..models.message import Message
from ..schemas.conversation import (
    ConversationResponse, ConversationCreate, ConversationUpdate,
    ConversationListResponse, ConversationSearchRequest, ConversationSearchResponse,
    ConversationStatsResponse, ConversationBulkAction, ConversationBulkResponse,
    ConversationCloseRequest, ConversationEscalateRequest, ConversationAssignRequest,
    ConversationTagRequest, ConversationAnalytics
)
from ..schemas.message import (
    MessageResponse, MessageCreate, MessageUpdate, MessageListResponse,
    MessageSearchRequest, MessageSearchResponse, MessageStatsResponse,
    MessageBulkAction, MessageBulkResponse, WhatsAppMessageRequest,
    WhatsAppMessageResponse, WhatsAppWebhookEvent, MessageTemplateResponse
)
from ..core.security import get_current_active_user, require_scope
from ..services.whatsapp import WhatsAppService
from ..services.ai_services import AIService
from ..services.file_upload import FileUploadService

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])
logger = logging.getLogger(__name__)

# Initialize services
whatsapp_service = WhatsAppService()
ai_service = AIService()
file_service = FileUploadService()

# Conversations
@router.get("/conversations", response_model=List[ConversationListResponse])
async def get_conversations(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    assigned_to: Optional[int] = None,
    limit: int = 20,
    offset: int = 0
):
    """Get user's conversations"""
    try:
        conversations = whatsapp_service.get_user_conversations(
            db, current_user.id,
            status=status,
            priority=priority,
            category=category,
            assigned_to=assigned_to,
            limit=limit,
            offset=offset
        )
        return conversations
    except Exception as e:
        logger.error(f"Error fetching conversations: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch conversations"
        )

@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get specific conversation"""
    try:
        conversation = whatsapp_service.get_conversation(
            db, current_user.id, conversation_id
        )
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        return conversation
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch conversation"
        )

@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(
    conversation_data: ConversationCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create new conversation"""
    try:
        conversation = whatsapp_service.create_conversation(
            db, current_user.id, conversation_data
        )
        
        # Initialize AI analysis if enabled
        if conversation.ai_enabled:
            background_tasks.add_task(
                ai_service.analyze_conversation_context,
                conversation.id
            )
        
        return conversation
    except Exception as e:
        logger.error(f"Error creating conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create conversation"
        )

@router.put("/conversations/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: int,
    conversation_data: ConversationUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update conversation"""
    try:
        conversation = whatsapp_service.update_conversation(
            db, current_user.id, conversation_id, conversation_data
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        return conversation
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update conversation"
        )

@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete conversation"""
    try:
        success = whatsapp_service.delete_conversation(
            db, current_user.id, conversation_id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        return {"message": "Conversation deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete conversation"
        )

# Conversation Actions
@router.post("/conversations/{conversation_id}/close")
async def close_conversation(
    conversation_id: int,
    close_data: ConversationCloseRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Close conversation"""
    try:
        success = whatsapp_service.close_conversation(
            db, current_user.id, conversation_id, close_data
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        return {"message": "Conversation closed successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error closing conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to close conversation"
        )

@router.post("/conversations/{conversation_id}/escalate")
async def escalate_conversation(
    conversation_id: int,
    escalate_data: ConversationEscalateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Escalate conversation"""
    try:
        success = whatsapp_service.escalate_conversation(
            db, current_user.id, conversation_id, escalate_data
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Send escalation notification
        background_tasks.add_task(
            whatsapp_service.send_escalation_notification,
            conversation_id, escalate_data.escalate_to
        )
        
        return {"message": "Conversation escalated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error escalating conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to escalate conversation"
        )

@router.post("/conversations/{conversation_id}/assign")
async def assign_conversation(
    conversation_id: int,
    assign_data: ConversationAssignRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Assign conversation to user"""
    try:
        success = whatsapp_service.assign_conversation(
            db, current_user.id, conversation_id, assign_data
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Send assignment notification
        background_tasks.add_task(
            whatsapp_service.send_assignment_notification,
            conversation_id, assign_data.assigned_to
        )
        
        return {"message": "Conversation assigned successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error assigning conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to assign conversation"
        )

@router.post("/conversations/{conversation_id}/tags")
async def add_conversation_tags(
    conversation_id: int,
    tag_data: ConversationTagRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Add tags to conversation"""
    try:
        success = whatsapp_service.add_conversation_tags(
            db, current_user.id, conversation_id, tag_data.tags
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        return {"message": "Tags added successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding tags: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to add tags"
        )

# Messages
@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageListResponse])
async def get_conversation_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    limit: int = 50,
    offset: int = 0,
    message_type: Optional[str] = None
):
    """Get messages in conversation"""
    try:
        messages = whatsapp_service.get_conversation_messages(
            db, current_user.id, conversation_id,
            limit=limit, offset=offset, message_type=message_type
        )
        return messages
    except Exception as e:
        logger.error(f"Error fetching messages: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch messages"
        )

@router.get("/messages/{message_id}", response_model=MessageResponse)
async def get_message(
    message_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get specific message"""
    try:
        message = whatsapp_service.get_message(db, current_user.id, message_id)
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Message not found"
            )
        return message
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching message: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch message"
        )

@router.post("/messages", response_model=MessageResponse)
async def send_message(
    message_data: MessageCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Send WhatsApp message"""
    try:
        # Create message record
        message = whatsapp_service.create_message(
            db, current_user.id, message_data
        )
        
        # Send via WhatsApp API
        background_tasks.add_task(
            whatsapp_service.send_whatsapp_message,
            message.id
        )
        
        # Process with AI if enabled
        if message.conversation.ai_enabled:
            background_tasks.add_task(
                ai_service.process_outgoing_message,
                message.id
            )
        
        return message
    except Exception as e:
        logger.error(f"Error sending message: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send message"
        )

@router.put("/messages/{message_id}", response_model=MessageResponse)
async def update_message(
    message_id: int,
    message_data: MessageUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update message"""
    try:
        message = whatsapp_service.update_message(
            db, current_user.id, message_id, message_data
        )
        
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Message not found"
            )
        
        return message
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating message: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update message"
        )

@router.delete("/messages/{message_id}")
async def delete_message(
    message_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete message"""
    try:
        success = whatsapp_service.delete_message(
            db, current_user.id, message_id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Message not found"
            )
        
        return {"message": "Message deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting message: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete message"
        )

# Media Upload
@router.post("/messages/upload-media")
async def upload_media(
    file: UploadFile = File(...),
    conversation_id: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Upload media for WhatsApp message"""
    try:
        # Upload file
        uploaded_file = await file_service.upload_file(
            db, current_user.id, file
        )
        
        # Process for WhatsApp
        media_info = whatsapp_service.process_media_for_whatsapp(
            uploaded_file
        )
        
        return {
            "file_id": uploaded_file.id,
            "media_url": media_info["url"],
            "media_type": media_info["type"],
            "thumbnail_url": media_info.get("thumbnail_url")
        }
    except Exception as e:
        logger.error(f"Error uploading media: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload media"
        )

# Search
@router.post("/conversations/search", response_model=ConversationSearchResponse)
async def search_conversations(
    search_request: ConversationSearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Search conversations"""
    try:
        results = whatsapp_service.search_conversations(
            db, current_user.id, search_request
        )
        return results
    except Exception as e:
        logger.error(f"Error searching conversations: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search conversations"
        )

@router.post("/messages/search", response_model=MessageSearchResponse)
async def search_messages(
    search_request: MessageSearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Search messages"""
    try:
        results = whatsapp_service.search_messages(
            db, current_user.id, search_request
        )
        return results
    except Exception as e:
        logger.error(f"Error searching messages: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search messages"
        )

# Statistics
@router.get("/stats/conversations", response_model=ConversationStatsResponse)
async def get_conversation_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    period_days: int = 30
):
    """Get conversation statistics"""
    try:
        stats = whatsapp_service.get_conversation_stats(
            db, current_user.id, period_days=period_days
        )
        return stats
    except Exception as e:
        logger.error(f"Error fetching conversation stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch conversation statistics"
        )

@router.get("/stats/messages", response_model=MessageStatsResponse)
async def get_message_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    period_days: int = 30
):
    """Get message statistics"""
    try:
        stats = whatsapp_service.get_message_stats(
            db, current_user.id, period_days=period_days
        )
        return stats
    except Exception as e:
        logger.error(f"Error fetching message stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch message statistics"
        )

# Bulk Operations
@router.post("/conversations/bulk", response_model=ConversationBulkResponse)
async def bulk_conversation_action(
    bulk_action: ConversationBulkAction,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Perform bulk action on conversations"""
    try:
        result = whatsapp_service.bulk_conversation_action(
            db, current_user.id, bulk_action
        )
        
        # Process in background for large operations
        if len(bulk_action.conversation_ids) > 10:
            background_tasks.add_task(
                whatsapp_service.process_bulk_conversation_action,
                current_user.id, bulk_action
            )
        
        return result
    except Exception as e:
        logger.error(f"Error performing bulk action: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to perform bulk action"
        )

@router.post("/messages/bulk", response_model=MessageBulkResponse)
async def bulk_message_action(
    bulk_action: MessageBulkAction,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Perform bulk action on messages"""
    try:
        result = whatsapp_service.bulk_message_action(
            db, current_user.id, bulk_action
        )
        
        # Process in background for large operations
        if len(bulk_action.message_ids) > 10:
            background_tasks.add_task(
                whatsapp_service.process_bulk_message_action,
                current_user.id, bulk_action
            )
        
        return result
    except Exception as e:
        logger.error(f"Error performing bulk action: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to perform bulk action"
        )

# Templates
@router.get("/templates", response_model=List[MessageTemplateResponse])
async def get_message_templates(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    category: Optional[str] = None,
    language: Optional[str] = None
):
    """Get WhatsApp message templates"""
    try:
        templates = whatsapp_service.get_message_templates(
            db, current_user.id, category=category, language=language
        )
        return templates
    except Exception as e:
        logger.error(f"Error fetching templates: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch message templates"
        )

# WhatsApp API Integration
@router.post("/api/send", response_model=WhatsAppMessageResponse)
async def send_whatsapp_api_message(
    message_request: WhatsAppMessageRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Send message via WhatsApp Business API"""
    try:
        response = await whatsapp_service.send_api_message(
            db, current_user.id, message_request
        )
        
        # Log message in database
        background_tasks.add_task(
            whatsapp_service.log_api_message,
            current_user.id, message_request, response
        )
        
        return response
    except Exception as e:
        logger.error(f"Error sending WhatsApp API message: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send WhatsApp message"
        )

# Webhooks
@router.post("/webhooks/whatsapp")
async def whatsapp_webhook(
    webhook_event: WhatsAppWebhookEvent,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Handle WhatsApp webhook events"""
    try:
        # Verify webhook signature if configured
        # webhook_service.verify_signature(request)
        
        # Process webhook event
        background_tasks.add_task(
            whatsapp_service.process_webhook_event,
            db, webhook_event
        )
        
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Error processing WhatsApp webhook: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process webhook"
        )

@router.get("/webhooks/whatsapp")
async def whatsapp_webhook_verification(
    hub_mode: str,
    hub_verify_token: str,
    hub_challenge: str
):
    """Verify WhatsApp webhook"""
    try:
        if hub_mode == "subscribe" and hub_verify_token == whatsapp_service.webhook_verify_token:
            return JSONResponse(content=int(hub_challenge))
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid verification token"
            )
    except Exception as e:
        logger.error(f"Error verifying WhatsApp webhook: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify webhook"
        )

# Analytics
@router.get("/analytics", response_model=ConversationAnalytics)
async def get_whatsapp_analytics(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    period_days: int = 30
):
    """Get WhatsApp analytics"""
    try:
        analytics = whatsapp_service.get_analytics(
            db, current_user.id, period_days=period_days
        )
        return analytics
    except Exception as e:
        logger.error(f"Error fetching analytics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch analytics"
        )

# Connection Status
@router.get("/connection/status")
async def get_connection_status(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get WhatsApp connection status"""
    try:
        status_info = whatsapp_service.get_connection_status(
            db, current_user.id
        )
        return status_info
    except Exception as e:
        logger.error(f"Error fetching connection status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch connection status"
        )

@router.post("/connection/connect")
async def connect_whatsapp(
    phone_number: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Connect WhatsApp account"""
    try:
        result = whatsapp_service.connect_account(
            db, current_user.id, phone_number
        )
        
        # Initialize connection in background
        background_tasks.add_task(
            whatsapp_service.initialize_connection,
            current_user.id, phone_number
        )
        
        return result
    except Exception as e:
        logger.error(f"Error connecting WhatsApp: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to connect WhatsApp account"
        )

@router.post("/connection/disconnect")
async def disconnect_whatsapp(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Disconnect WhatsApp account"""
    try:
        success = whatsapp_service.disconnect_account(
            db, current_user.id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No active WhatsApp connection found"
            )
        
        return {"message": "WhatsApp account disconnected successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error disconnecting WhatsApp: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to disconnect WhatsApp account"
        )