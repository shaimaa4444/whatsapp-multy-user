#!/usr/bin/env python3
"""
WhatsApp API endpoints
Handles WhatsApp integration, webhooks, and messaging
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status, BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
import hmac
import hashlib
import json

from app.database import get_db
from app.core.security import get_current_active_user
from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.user import User
from app.models.conversation import MessageType, MessageDirection, MessageStatus
from app.schemas.whatsapp import (
    WhatsAppWebhookPayload,
    WhatsAppMessageRequest,
    WhatsAppMessageResponse,
    WhatsAppStatusResponse,
    WhatsAppContactResponse,
    QRCodeResponse,
    WebhookVerification
)
from app.services.whatsapp import WhatsAppService
from app.services.conversation import ConversationService
from app.services.ai import AIService
from app.services.subscription import SubscriptionService

router = APIRouter()
settings = get_settings()
logger = get_logger(__name__)


@router.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(..., alias="hub.mode"),
    hub_challenge: str = Query(..., alias="hub.challenge"),
    hub_verify_token: str = Query(..., alias="hub.verify_token")
):
    """
    Verify WhatsApp webhook
    """
    try:
        if hub_mode == "subscribe" and hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
            logger.info("WhatsApp webhook verified successfully")
            return int(hub_challenge)
        else:
            logger.warning(f"Invalid webhook verification attempt: mode={hub_mode}, token={hub_verify_token}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid verification token"
            )
    except Exception as e:
        logger.error(f"Error verifying webhook: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Webhook verification failed"
        )


@router.post("/webhook")
async def handle_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle WhatsApp webhook events
    """
    try:
        # Get raw body for signature verification
        body = await request.body()
        
        # Verify webhook signature
        signature = request.headers.get("X-Hub-Signature-256")
        if not verify_webhook_signature(body, signature):
            logger.warning("Invalid webhook signature")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid signature"
            )
        
        # Parse webhook payload
        payload = json.loads(body.decode('utf-8'))
        
        # Process webhook in background
        background_tasks.add_task(
            process_webhook_payload,
            payload,
            db
        )
        
        logger.info("Webhook received and queued for processing")
        return JSONResponse(content={"status": "ok"}, status_code=200)
        
    except json.JSONDecodeError:
        logger.error("Invalid JSON in webhook payload")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload"
        )
    except Exception as e:
        logger.error(f"Error handling webhook: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Webhook processing failed"
        )


async def process_webhook_payload(payload: Dict[str, Any], db: AsyncSession):
    """
    Process WhatsApp webhook payload in background
    """
    try:
        whatsapp_service = WhatsAppService()
        conversation_service = ConversationService(db)
        ai_service = AIService(db)
        
        # Extract entry data
        if "entry" not in payload:
            logger.warning("No entry data in webhook payload")
            return
        
        for entry in payload["entry"]:
            if "changes" not in entry:
                continue
                
            for change in entry["changes"]:
                if change.get("field") != "messages":
                    continue
                    
                value = change.get("value", {})
                
                # Process incoming messages
                if "messages" in value:
                    await process_incoming_messages(
                        value["messages"],
                        value.get("contacts", []),
                        conversation_service,
                        ai_service,
                        db
                    )
                
                # Process message statuses
                if "statuses" in value:
                    await process_message_statuses(
                        value["statuses"],
                        conversation_service
                    )
                    
    except Exception as e:
        logger.error(f"Error processing webhook payload: {str(e)}")


async def process_incoming_messages(
    messages: List[Dict[str, Any]],
    contacts: List[Dict[str, Any]],
    conversation_service: ConversationService,
    ai_service: AIService,
    db: AsyncSession
):
    """
    Process incoming WhatsApp messages
    """
    try:
        # Create contact lookup
        contact_lookup = {contact["wa_id"]: contact for contact in contacts}
        
        for message in messages:
            from_number = message.get("from")
            message_id = message.get("id")
            timestamp = message.get("timestamp")
            
            # Get contact info
            contact = contact_lookup.get(from_number, {})
            contact_name = contact.get("profile", {}).get("name", from_number)
            
            # Find or create conversation
            conversation = await conversation_service.get_or_create_conversation(
                contact_phone=from_number,
                contact_name=contact_name
            )
            
            if not conversation:
                logger.error(f"Failed to create conversation for {from_number}")
                continue
            
            # Extract message content
            message_type, content, media_url = extract_message_content(message)
            
            # Save incoming message
            saved_message = await conversation_service.create_message(
                conversation_id=conversation.id,
                whatsapp_message_id=message_id,
                message_type=message_type,
                content=content,
                media_url=media_url,
                direction=MessageDirection.INBOUND,
                timestamp=timestamp
            )
            
            logger.info(f"Saved incoming message {message_id} for conversation {conversation.id}")
            
            # Check if AI auto-reply is enabled
            if conversation.ai_enabled and conversation.auto_reply_enabled:
                try:
                    # Generate AI reply
                    ai_reply = await ai_service.generate_reply(
                        conversation=conversation,
                        incoming_message=saved_message,
                        user_id=conversation.user_id
                    )
                    
                    if ai_reply:
                        # Send AI reply
                        whatsapp_service = WhatsAppService()
                        reply_message_id = await whatsapp_service.send_message(
                            to=from_number,
                            message_type=MessageType.TEXT,
                            content=ai_reply
                        )
                        
                        # Save AI reply message
                        await conversation_service.create_message(
                            conversation_id=conversation.id,
                            whatsapp_message_id=reply_message_id,
                            message_type=MessageType.TEXT,
                            content=ai_reply,
                            direction=MessageDirection.OUTBOUND,
                            is_ai_generated=True
                        )
                        
                        logger.info(f"Sent AI reply {reply_message_id} for conversation {conversation.id}")
                        
                except Exception as e:
                    logger.error(f"Error generating AI reply for conversation {conversation.id}: {str(e)}")
                    
    except Exception as e:
        logger.error(f"Error processing incoming messages: {str(e)}")


async def process_message_statuses(
    statuses: List[Dict[str, Any]],
    conversation_service: ConversationService
):
    """
    Process WhatsApp message status updates
    """
    try:
        for status_update in statuses:
            message_id = status_update.get("id")
            status_value = status_update.get("status")
            timestamp = status_update.get("timestamp")
            
            # Map WhatsApp status to our enum
            message_status = map_whatsapp_status(status_value)
            
            if message_status:
                # Update message status
                await conversation_service.update_message_status(
                    whatsapp_message_id=message_id,
                    status=message_status,
                    timestamp=timestamp
                )
                
                logger.info(f"Updated message {message_id} status to {message_status}")
                
    except Exception as e:
        logger.error(f"Error processing message statuses: {str(e)}")


def extract_message_content(message: Dict[str, Any]) -> tuple:
    """
    Extract message type, content, and media URL from WhatsApp message
    """
    message_type = MessageType.TEXT
    content = ""
    media_url = None
    
    if "text" in message:
        message_type = MessageType.TEXT
        content = message["text"].get("body", "")
    elif "image" in message:
        message_type = MessageType.IMAGE
        content = message["image"].get("caption", "")
        media_url = message["image"].get("id")
    elif "audio" in message:
        message_type = MessageType.AUDIO
        media_url = message["audio"].get("id")
    elif "video" in message:
        message_type = MessageType.VIDEO
        content = message["video"].get("caption", "")
        media_url = message["video"].get("id")
    elif "document" in message:
        message_type = MessageType.DOCUMENT
        content = message["document"].get("filename", "")
        media_url = message["document"].get("id")
    
    return message_type, content, media_url


def map_whatsapp_status(status: str) -> Optional[MessageStatus]:
    """
    Map WhatsApp status to our MessageStatus enum
    """
    status_mapping = {
        "sent": MessageStatus.SENT,
        "delivered": MessageStatus.DELIVERED,
        "read": MessageStatus.READ,
        "failed": MessageStatus.FAILED
    }
    return status_mapping.get(status)


def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    """
    Verify WhatsApp webhook signature
    """
    if not signature or not signature.startswith("sha256="):
        return False
    
    expected_signature = hmac.new(
        settings.WHATSAPP_WEBHOOK_SECRET.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    received_signature = signature[7:]  # Remove 'sha256=' prefix
    
    return hmac.compare_digest(expected_signature, received_signature)


@router.post("/send-message", response_model=WhatsAppMessageResponse)
async def send_message(
    message_request: WhatsAppMessageRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Send WhatsApp message
    """
    try:
        # Check user subscription and usage limits
        subscription_service = SubscriptionService(db)
        can_send = await subscription_service.check_message_limit(current_user.id)
        
        if not can_send:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Message limit exceeded for current subscription"
            )
        
        whatsapp_service = WhatsAppService()
        conversation_service = ConversationService(db)
        
        # Send message via WhatsApp
        message_id = await whatsapp_service.send_message(
            to=message_request.to,
            message_type=message_request.message_type,
            content=message_request.content,
            media_url=message_request.media_url
        )
        
        # Find or create conversation
        conversation = await conversation_service.get_or_create_conversation(
            contact_phone=message_request.to,
            user_id=current_user.id
        )
        
        # Save message to database
        saved_message = await conversation_service.create_message(
            conversation_id=conversation.id,
            whatsapp_message_id=message_id,
            message_type=message_request.message_type,
            content=message_request.content,
            media_url=message_request.media_url,
            direction=MessageDirection.OUTBOUND
        )
        
        # Record usage
        await subscription_service.record_message_usage(current_user.id)
        
        logger.info(f"Sent message {message_id} by user {current_user.id}")
        return WhatsAppMessageResponse(
            message_id=message_id,
            status="sent",
            message="Message sent successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending message for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send message"
        )


@router.get("/status", response_model=WhatsAppStatusResponse)
async def get_whatsapp_status(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get WhatsApp connection status
    """
    try:
        whatsapp_service = WhatsAppService()
        status_info = await whatsapp_service.get_connection_status(current_user.id)
        
        logger.info(f"Retrieved WhatsApp status for user {current_user.id}")
        return status_info
        
    except Exception as e:
        logger.error(f"Error getting WhatsApp status for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get WhatsApp status"
        )


@router.post("/connect")
async def connect_whatsapp(
    current_user: User = Depends(get_current_active_user)
):
    """
    Initialize WhatsApp connection
    """
    try:
        whatsapp_service = WhatsAppService()
        connection_result = await whatsapp_service.initialize_connection(current_user.id)
        
        logger.info(f"Initialized WhatsApp connection for user {current_user.id}")
        return connection_result
        
    except Exception as e:
        logger.error(f"Error connecting WhatsApp for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to connect WhatsApp"
        )


@router.post("/disconnect")
async def disconnect_whatsapp(
    current_user: User = Depends(get_current_active_user)
):
    """
    Disconnect WhatsApp
    """
    try:
        whatsapp_service = WhatsAppService()
        await whatsapp_service.disconnect(current_user.id)
        
        logger.info(f"Disconnected WhatsApp for user {current_user.id}")
        return {"message": "WhatsApp disconnected successfully"}
        
    except Exception as e:
        logger.error(f"Error disconnecting WhatsApp for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to disconnect WhatsApp"
        )


@router.get("/qr-code", response_model=QRCodeResponse)
async def get_qr_code(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get QR code for WhatsApp Web authentication
    """
    try:
        whatsapp_service = WhatsAppService()
        qr_code = await whatsapp_service.get_qr_code(current_user.id)
        
        if not qr_code:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="QR code not available"
            )
        
        logger.info(f"Generated QR code for user {current_user.id}")
        return QRCodeResponse(
            qr_code=qr_code,
            expires_in=300  # 5 minutes
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting QR code for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get QR code"
        )


@router.get("/contacts", response_model=List[WhatsAppContactResponse])
async def get_contacts(
    search: Optional[str] = Query(None, description="Search contacts"),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get WhatsApp contacts
    """
    try:
        whatsapp_service = WhatsAppService()
        contacts = await whatsapp_service.get_contacts(
            user_id=current_user.id,
            search=search,
            limit=limit
        )
        
        logger.info(f"Retrieved {len(contacts)} contacts for user {current_user.id}")
        return contacts
        
    except Exception as e:
        logger.error(f"Error getting contacts for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get contacts"
        )


@router.get("/media/{media_id}")
async def download_media(
    media_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Download WhatsApp media
    """
    try:
        whatsapp_service = WhatsAppService()
        media_data = await whatsapp_service.download_media(
            media_id=media_id,
            user_id=current_user.id
        )
        
        if not media_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Media not found"
            )
        
        logger.info(f"Downloaded media {media_id} for user {current_user.id}")
        return media_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading media {media_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download media"
        )


# Admin endpoints
@router.get("/admin/connections")
async def list_whatsapp_connections(
    current_user: User = Depends(get_current_active_user)
):
    """
    List all WhatsApp connections (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        whatsapp_service = WhatsAppService()
        connections = await whatsapp_service.list_all_connections()
        
        logger.info(f"Listed all WhatsApp connections by admin {current_user.id}")
        return connections
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing WhatsApp connections: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list WhatsApp connections"
        )


@router.post("/admin/broadcast")
async def send_broadcast_message(
    message_request: WhatsAppMessageRequest,
    recipient_list: List[str],
    current_user: User = Depends(get_current_active_user)
):
    """
    Send broadcast message (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        whatsapp_service = WhatsAppService()
        results = await whatsapp_service.send_broadcast(
            recipients=recipient_list,
            message_type=message_request.message_type,
            content=message_request.content,
            media_url=message_request.media_url
        )
        
        logger.info(f"Sent broadcast message to {len(recipient_list)} recipients by admin {current_user.id}")
        return {
            "message": "Broadcast sent",
            "results": results,
            "total_recipients": len(recipient_list)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending broadcast message: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send broadcast message"
        )