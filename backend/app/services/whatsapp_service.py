import asyncio
import logging
import json
import hmac
import hashlib
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
import httpx
import aioredis
from fastapi import HTTPException

from ..core.config import settings
from ..models.conversation import Conversation
from ..models.message import Message
from ..models.user import User
from ..schemas.message import (
    MessageCreate, MessageUpdate, MessageResponse,
    MessageType, MessageDirection, MessageStatus, MessageSender,
    MediaContent, LocationContent, ContactContent,
    InteractiveContent, TemplateContent,
    WhatsAppMessageRequest, WhatsAppMessageResponse,
    WhatsAppWebhookEvent
)
from ..schemas.conversation import (
    ConversationCreate, ConversationUpdate, ConversationResponse,
    ConversationStatus, ConversationPriority
)
from ..services.ai_services import ai_service

logger = logging.getLogger(__name__)

class WhatsAppService:
    def __init__(self):
        self.base_url = "https://graph.facebook.com/v18.0"
        self.access_token = settings.WHATSAPP_ACCESS_TOKEN
        self.phone_number_id = settings.WHATSAPP_PHONE_NUMBER_ID
        self.webhook_verify_token = settings.WHATSAPP_WEBHOOK_VERIFY_TOKEN
        self.webhook_secret = settings.WHATSAPP_WEBHOOK_SECRET
        
        # Redis for caching and rate limiting
        self.redis = None
        
        # HTTP client for API calls
        self.http_client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }
        )

    async def initialize_redis(self):
        """Initialize Redis connection"""
        try:
            self.redis = await aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True
            )
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis = None

    async def send_message(
        self, 
        db: Session, 
        user_id: int, 
        request: WhatsAppMessageRequest
    ) -> WhatsAppMessageResponse:
        """Send message via WhatsApp Business API"""
        try:
            # Check rate limits
            if not await self._check_rate_limit(user_id):
                raise HTTPException(status_code=429, detail="Rate limit exceeded")
            
            # Get or create conversation
            conversation = await self._get_or_create_conversation(
                db, user_id, request.to
            )
            
            # Prepare WhatsApp API payload
            payload = await self._prepare_message_payload(request)
            
            # Send message to WhatsApp API
            response = await self._send_to_whatsapp_api(payload)
            
            if response.get("error"):
                raise HTTPException(
                    status_code=400, 
                    detail=f"WhatsApp API error: {response['error']['message']}"
                )
            
            # Save message to database
            message_data = MessageCreate(
                conversation_id=conversation.id,
                whatsapp_message_id=response["messages"][0]["id"],
                direction=MessageDirection.OUTBOUND,
                sender=MessageSender.USER,
                message_type=request.type,
                content=request.content,
                media_content=request.media,
                location_content=request.location,
                contact_content=request.contact,
                interactive_content=request.interactive,
                template_content=request.template,
                status=MessageStatus.SENT,
                metadata={
                    "whatsapp_response": response,
                    "api_request": payload
                }
            )
            
            message = await self._create_message(db, user_id, message_data)
            
            # Update conversation
            conversation.last_message_id = message.id
            conversation.last_message_at = datetime.utcnow()
            conversation.updated_at = datetime.utcnow()
            db.commit()
            
            return WhatsAppMessageResponse(
                message_id=response["messages"][0]["id"],
                status="sent",
                timestamp=datetime.utcnow(),
                conversation_id=conversation.id,
                internal_message_id=message.id
            )
            
        except Exception as e:
            logger.error(f"Error sending WhatsApp message: {e}")
            raise

    async def _prepare_message_payload(self, request: WhatsAppMessageRequest) -> Dict[str, Any]:
        """Prepare WhatsApp API message payload"""
        payload = {
            "messaging_product": "whatsapp",
            "to": request.to,
            "type": request.type.value
        }
        
        if request.type == MessageType.TEXT:
            payload["text"] = {"body": request.content}
            
        elif request.type == MessageType.IMAGE and request.media:
            payload["image"] = {
                "link": request.media.url,
                "caption": request.media.caption
            }
            
        elif request.type == MessageType.VIDEO and request.media:
            payload["video"] = {
                "link": request.media.url,
                "caption": request.media.caption
            }
            
        elif request.type == MessageType.AUDIO and request.media:
            payload["audio"] = {"link": request.media.url}
            
        elif request.type == MessageType.DOCUMENT and request.media:
            payload["document"] = {
                "link": request.media.url,
                "filename": request.media.filename,
                "caption": request.media.caption
            }
            
        elif request.type == MessageType.LOCATION and request.location:
            payload["location"] = {
                "latitude": request.location.latitude,
                "longitude": request.location.longitude,
                "name": request.location.name,
                "address": request.location.address
            }
            
        elif request.type == MessageType.CONTACT and request.contact:
            payload["contacts"] = [{
                "name": {
                    "formatted_name": request.contact.name,
                    "first_name": request.contact.first_name,
                    "last_name": request.contact.last_name
                },
                "phones": [{
                    "phone": request.contact.phone,
                    "type": "MAIN"
                }]
            }]
            
        elif request.type == MessageType.INTERACTIVE and request.interactive:
            payload["interactive"] = {
                "type": request.interactive.type,
                "header": request.interactive.header,
                "body": {"text": request.interactive.body},
                "footer": {"text": request.interactive.footer} if request.interactive.footer else None,
                "action": request.interactive.action
            }
            
        elif request.type == MessageType.TEMPLATE and request.template:
            payload["template"] = {
                "name": request.template.name,
                "language": {"code": request.template.language},
                "components": request.template.components
            }
        
        return payload

    async def _send_to_whatsapp_api(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Send message to WhatsApp Business API"""
        try:
            url = f"{self.base_url}/{self.phone_number_id}/messages"
            
            response = await self.http_client.post(url, json=payload)
            response.raise_for_status()
            
            return response.json()
            
        except httpx.HTTPStatusError as e:
            logger.error(f"WhatsApp API HTTP error: {e.response.status_code} - {e.response.text}")
            return {"error": {"message": f"HTTP {e.response.status_code}: {e.response.text}"}}
        except Exception as e:
            logger.error(f"WhatsApp API error: {e}")
            return {"error": {"message": str(e)}}

    async def handle_webhook(
        self, 
        db: Session, 
        payload: Dict[str, Any],
        signature: Optional[str] = None
    ) -> Dict[str, Any]:
        """Handle incoming WhatsApp webhook"""
        try:
            # Verify webhook signature
            if signature and not self._verify_webhook_signature(payload, signature):
                raise HTTPException(status_code=401, detail="Invalid webhook signature")
            
            # Process webhook events
            results = []
            
            for entry in payload.get("entry", []):
                for change in entry.get("changes", []):
                    if change.get("field") == "messages":
                        result = await self._process_message_webhook(db, change["value"])
                        results.append(result)
            
            return {"status": "success", "processed": len(results)}
            
        except Exception as e:
            logger.error(f"Error handling webhook: {e}")
            raise

    def _verify_webhook_signature(self, payload: Dict[str, Any], signature: str) -> bool:
        """Verify webhook signature"""
        try:
            if not self.webhook_secret:
                return True  # Skip verification if no secret configured
            
            expected_signature = hmac.new(
                self.webhook_secret.encode(),
                json.dumps(payload, separators=(',', ':')).encode(),
                hashlib.sha256
            ).hexdigest()
            
            return hmac.compare_digest(f"sha256={expected_signature}", signature)
            
        except Exception as e:
            logger.error(f"Error verifying webhook signature: {e}")
            return False

    async def _process_message_webhook(self, db: Session, value: Dict[str, Any]) -> Dict[str, Any]:
        """Process incoming message webhook"""
        try:
            # Process incoming messages
            for message_data in value.get("messages", []):
                await self._process_incoming_message(db, message_data, value.get("metadata", {}))
            
            # Process message status updates
            for status_data in value.get("statuses", []):
                await self._process_message_status(db, status_data)
            
            return {"status": "processed"}
            
        except Exception as e:
            logger.error(f"Error processing message webhook: {e}")
            return {"status": "error", "error": str(e)}

    async def _process_incoming_message(
        self, 
        db: Session, 
        message_data: Dict[str, Any],
        metadata: Dict[str, Any]
    ):
        """Process incoming message from WhatsApp"""
        try:
            phone_number = metadata.get("phone_number_id")
            from_number = message_data.get("from")
            
            # Find user by phone number (simplified - you might need more complex logic)
            user = db.query(User).filter(
                User.whatsapp_phone == phone_number
            ).first()
            
            if not user:
                logger.warning(f"No user found for phone number: {phone_number}")
                return
            
            # Get or create conversation
            conversation = await self._get_or_create_conversation(
                db, user.id, from_number
            )
            
            # Parse message content
            message_type, content, media, location, contact = self._parse_message_content(message_data)
            
            # Create message record
            message_create = MessageCreate(
                conversation_id=conversation.id,
                whatsapp_message_id=message_data.get("id"),
                direction=MessageDirection.INBOUND,
                sender=MessageSender.CUSTOMER,
                message_type=message_type,
                content=content,
                media_content=media,
                location_content=location,
                contact_content=contact,
                status=MessageStatus.RECEIVED,
                metadata={
                    "webhook_data": message_data,
                    "timestamp": message_data.get("timestamp")
                }
            )
            
            message = await self._create_message(db, user.id, message_create)
            
            # Update conversation
            conversation.last_message_id = message.id
            conversation.last_message_at = datetime.utcnow()
            conversation.message_count += 1
            conversation.updated_at = datetime.utcnow()
            
            # Set status to active if it was closed
            if conversation.status == ConversationStatus.CLOSED:
                conversation.status = ConversationStatus.ACTIVE
            
            db.commit()
            
            # Process with AI if enabled
            if user.ai_settings and user.ai_settings.get("auto_response_enabled"):
                await self._process_with_ai(db, user.id, conversation.id, message.id)
            
        except Exception as e:
            logger.error(f"Error processing incoming message: {e}")
            raise

    def _parse_message_content(self, message_data: Dict[str, Any]) -> tuple:
        """Parse message content from webhook data"""
        message_type = MessageType.TEXT
        content = ""
        media = None
        location = None
        contact = None
        
        if "text" in message_data:
            message_type = MessageType.TEXT
            content = message_data["text"]["body"]
            
        elif "image" in message_data:
            message_type = MessageType.IMAGE
            media = MediaContent(
                media_id=message_data["image"]["id"],
                mime_type=message_data["image"].get("mime_type"),
                caption=message_data["image"].get("caption", "")
            )
            
        elif "video" in message_data:
            message_type = MessageType.VIDEO
            media = MediaContent(
                media_id=message_data["video"]["id"],
                mime_type=message_data["video"].get("mime_type"),
                caption=message_data["video"].get("caption", "")
            )
            
        elif "audio" in message_data:
            message_type = MessageType.AUDIO
            media = MediaContent(
                media_id=message_data["audio"]["id"],
                mime_type=message_data["audio"].get("mime_type")
            )
            
        elif "document" in message_data:
            message_type = MessageType.DOCUMENT
            media = MediaContent(
                media_id=message_data["document"]["id"],
                mime_type=message_data["document"].get("mime_type"),
                filename=message_data["document"].get("filename"),
                caption=message_data["document"].get("caption", "")
            )
            
        elif "location" in message_data:
            message_type = MessageType.LOCATION
            loc_data = message_data["location"]
            location = LocationContent(
                latitude=loc_data["latitude"],
                longitude=loc_data["longitude"],
                name=loc_data.get("name"),
                address=loc_data.get("address")
            )
            
        elif "contacts" in message_data:
            message_type = MessageType.CONTACT
            contact_data = message_data["contacts"][0]
            contact = ContactContent(
                name=contact_data["name"]["formatted_name"],
                first_name=contact_data["name"].get("first_name"),
                last_name=contact_data["name"].get("last_name"),
                phone=contact_data["phones"][0]["phone"] if contact_data.get("phones") else None
            )
        
        return message_type, content, media, location, contact

    async def _process_message_status(self, db: Session, status_data: Dict[str, Any]):
        """Process message status update"""
        try:
            message_id = status_data.get("id")
            status = status_data.get("status")
            
            # Find message by WhatsApp message ID
            message = db.query(Message).filter(
                Message.whatsapp_message_id == message_id
            ).first()
            
            if not message:
                logger.warning(f"Message not found for status update: {message_id}")
                return
            
            # Update message status
            status_mapping = {
                "sent": MessageStatus.SENT,
                "delivered": MessageStatus.DELIVERED,
                "read": MessageStatus.READ,
                "failed": MessageStatus.FAILED
            }
            
            if status in status_mapping:
                message.status = status_mapping[status]
                message.updated_at = datetime.utcnow()
                
                # Add status timestamp
                if not message.metadata:
                    message.metadata = {}
                
                message.metadata[f"{status}_at"] = status_data.get("timestamp")
                
                db.commit()
            
        except Exception as e:
            logger.error(f"Error processing message status: {e}")
            raise

    async def _process_with_ai(
        self, 
        db: Session, 
        user_id: int, 
        conversation_id: int, 
        message_id: int
    ):
        """Process message with AI for auto-response"""
        try:
            # Get conversation context
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id
            ).first()
            
            if not conversation:
                return
            
            # Get recent messages for context
            recent_messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(desc(Message.created_at)).limit(10).all()
            
            # Prepare context for AI
            context = []
            for msg in reversed(recent_messages):
                role = "user" if msg.direction == MessageDirection.INBOUND else "assistant"
                context.append({
                    "role": role,
                    "content": msg.content or "[Media message]"
                })
            
            # Get AI response
            ai_response = await ai_service.generate_auto_response(
                db, user_id, context, conversation.customer_phone
            )
            
            if ai_response and ai_response.response:
                # Send AI response
                await self.send_message(
                    db, user_id,
                    WhatsAppMessageRequest(
                        to=conversation.customer_phone,
                        type=MessageType.TEXT,
                        content=ai_response.response
                    )
                )
            
        except Exception as e:
            logger.error(f"Error processing with AI: {e}")

    async def _get_or_create_conversation(
        self, 
        db: Session, 
        user_id: int, 
        customer_phone: str
    ) -> Conversation:
        """Get existing conversation or create new one"""
        try:
            # Look for existing active conversation
            conversation = db.query(Conversation).filter(
                and_(
                    Conversation.user_id == user_id,
                    Conversation.customer_phone == customer_phone,
                    Conversation.status.in_([ConversationStatus.ACTIVE, ConversationStatus.PENDING])
                )
            ).first()
            
            if conversation:
                return conversation
            
            # Create new conversation
            conversation_data = ConversationCreate(
                customer_phone=customer_phone,
                customer_name=customer_phone,  # Will be updated when we get contact info
                status=ConversationStatus.ACTIVE,
                priority=ConversationPriority.NORMAL,
                metadata={"created_via": "whatsapp_webhook"}
            )
            
            conversation = Conversation(
                user_id=user_id,
                customer_phone=conversation_data.customer_phone,
                customer_name=conversation_data.customer_name,
                status=conversation_data.status,
                priority=conversation_data.priority,
                tags=conversation_data.tags or [],
                metadata=conversation_data.metadata or {},
                ai_enabled=True  # Enable AI by default
            )
            
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            
            return conversation
            
        except Exception as e:
            logger.error(f"Error getting/creating conversation: {e}")
            raise

    async def _create_message(
        self, 
        db: Session, 
        user_id: int, 
        message_data: MessageCreate
    ) -> Message:
        """Create message record"""
        try:
            message = Message(
                conversation_id=message_data.conversation_id,
                user_id=user_id,
                whatsapp_message_id=message_data.whatsapp_message_id,
                direction=message_data.direction,
                sender=message_data.sender,
                message_type=message_data.message_type,
                content=message_data.content,
                media_content=message_data.media_content.dict() if message_data.media_content else None,
                location_content=message_data.location_content.dict() if message_data.location_content else None,
                contact_content=message_data.contact_content.dict() if message_data.contact_content else None,
                interactive_content=message_data.interactive_content.dict() if message_data.interactive_content else None,
                template_content=message_data.template_content.dict() if message_data.template_content else None,
                status=message_data.status,
                metadata=message_data.metadata or {}
            )
            
            db.add(message)
            db.commit()
            db.refresh(message)
            
            return message
            
        except Exception as e:
            logger.error(f"Error creating message: {e}")
            raise

    async def _check_rate_limit(self, user_id: int) -> bool:
        """Check if user has exceeded rate limits"""
        try:
            if not self.redis:
                return True  # Skip rate limiting if Redis not available
            
            # Check messages per minute
            key = f"rate_limit:messages:{user_id}:{datetime.utcnow().strftime('%Y%m%d%H%M')}"
            current_count = await self.redis.get(key)
            
            if current_count and int(current_count) >= 60:  # 60 messages per minute
                return False
            
            # Increment counter
            await self.redis.incr(key)
            await self.redis.expire(key, 60)
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking rate limit: {e}")
            return True  # Allow on error

    async def get_media_url(self, media_id: str) -> Optional[str]:
        """Get media URL from WhatsApp API"""
        try:
            url = f"{self.base_url}/{media_id}"
            
            response = await self.http_client.get(url)
            response.raise_for_status()
            
            data = response.json()
            return data.get("url")
            
        except Exception as e:
            logger.error(f"Error getting media URL: {e}")
            return None

    async def download_media(self, media_url: str) -> Optional[bytes]:
        """Download media from WhatsApp"""
        try:
            response = await self.http_client.get(media_url)
            response.raise_for_status()
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error downloading media: {e}")
            return None

    def verify_webhook_token(self, token: str) -> bool:
        """Verify webhook verification token"""
        return token == self.webhook_verify_token

    async def get_business_profile(self) -> Optional[Dict[str, Any]]:
        """Get WhatsApp Business profile"""
        try:
            url = f"{self.base_url}/{self.phone_number_id}"
            
            response = await self.http_client.get(url)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            logger.error(f"Error getting business profile: {e}")
            return None

    async def update_business_profile(
        self, 
        profile_data: Dict[str, Any]
    ) -> bool:
        """Update WhatsApp Business profile"""
        try:
            url = f"{self.base_url}/{self.phone_number_id}"
            
            response = await self.http_client.post(url, json=profile_data)
            response.raise_for_status()
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating business profile: {e}")
            return False

    def health_check(self) -> Dict[str, Any]:
        """Check WhatsApp service health"""
        return {
            "status": "healthy",
            "access_token_configured": bool(self.access_token),
            "phone_number_configured": bool(self.phone_number_id),
            "webhook_token_configured": bool(self.webhook_verify_token),
            "redis_connected": self.redis is not None
        }

    async def close(self):
        """Close HTTP client and Redis connection"""
        await self.http_client.aclose()
        if self.redis:
            await self.redis.close()

# Create global instance
whatsapp_service = WhatsAppService()