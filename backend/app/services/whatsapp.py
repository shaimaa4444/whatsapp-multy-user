#!/usr/bin/env python3
"""
WhatsApp Service
Handles WhatsApp integration, message processing, and webhook management
"""

from __future__ import annotations
import asyncio
import json
import time
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc, or_

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.conversation import Conversation
from app.models.message import Message, MessageType, MessageDirection, MessageStatus
from app.models.user import User
# Import moved to avoid circular import
from app.schemas.whatsapp import (
    WhatsAppMessageResponse,
    WhatsAppConnectionResponse,
    WhatsAppQRResponse,
    WhatsAppContactResponse,
    WhatsAppWebhookData,
    WhatsAppBroadcastRequest,
    WhatsAppBroadcastResponse
)
from app.integrations.whatsapp_client import WhatsAppClient
from app.services.ai import AIService
from app.services.subscription import SubscriptionService

settings = get_settings()
logger = get_logger(__name__)


class WhatsAppService:
    """Service for WhatsApp integration and message handling"""
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self.settings = settings
        self.logger = logger
        
        # Initialize WhatsApp client
        self.whatsapp_client = WhatsAppClient()
        
        # Initialize other services
        self.ai_service = AIService(db) if db else None
        self.subscription_service = SubscriptionService(db) if db else None
    
    async def process_webhook(
        self,
        webhook_data: WhatsAppWebhookData
    ) -> Dict[str, Any]:
        """Process incoming WhatsApp webhook"""
        try:
            self.logger.info(f"Processing webhook: {webhook_data.dict()}")
            
            if webhook_data.object == "whatsapp_business_account":
                for entry in webhook_data.entry:
                    for change in entry.changes:
                        if change.field == "messages":
                            await self._process_message_webhook(change.value)
                        elif change.field == "message_status":
                            await self._process_status_webhook(change.value)
            
            return {"status": "success", "processed": True}
            
        except Exception as e:
            self.logger.error(f"Error processing webhook: {str(e)}")
            raise
    
    async def send_message(
        self,
        user_id: int,
        to_phone: str,
        message_content: str,
        message_type: MessageType = MessageType.TEXT,
        media_url: Optional[str] = None,
        conversation_id: Optional[int] = None
    ) -> WhatsAppMessageResponse:
        """Send WhatsApp message"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Check user subscription and limits
            if self.subscription_service:
                can_send = await self.subscription_service.check_message_limit(user_id)
                if not can_send:
                    raise ValueError("Message limit exceeded for current subscription")
            
            # Get or create conversation
            if not conversation_id:
                conversation = await self._get_or_create_conversation(user_id, to_phone)
                conversation_id = conversation.id
            
            # Send message via WhatsApp API
            whatsapp_response = await self.whatsapp_client.send_message(
                to=to_phone,
                message_type=message_type.value,
                content=message_content,
                media_url=media_url
            )
            
            # Store message in database
            message = Message(
                conversation_id=conversation_id,
                whatsapp_message_id=whatsapp_response.get('message_id'),
                content=message_content,
                message_type=message_type,
                direction=MessageDirection.OUTGOING,
                status=MessageStatus.SENT,
                media_url=media_url,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(message)
            await self.db.commit()
            await self.db.refresh(message)
            
            # Update subscription usage
            if self.subscription_service:
                await self.subscription_service.record_message_usage(user_id)
            
            return WhatsAppMessageResponse(
                message_id=message.id,
                whatsapp_message_id=message.whatsapp_message_id,
                conversation_id=conversation_id,
                status=message.status,
                sent_at=message.created_at,
                to_phone=to_phone,
                content=message_content,
                message_type=message_type
            )
            
        except Exception as e:
            self.logger.error(f"Error sending message: {str(e)}")
            raise
    
    async def generate_ai_reply(
        self,
        conversation_id: int,
        user_id: int,
        incoming_message: str,
        auto_send: bool = False
    ) -> Optional[str]:
        """Generate AI reply for incoming message"""
        try:
            if not self.ai_service:
                return None
            
            # Check if AI is enabled for this conversation
            conversation = await self._get_conversation(conversation_id, user_id)
            if not conversation or not conversation.ai_enabled:
                return None
            
            # Check AI usage limits
            if self.subscription_service:
                can_use_ai = await self.subscription_service.check_ai_limit(user_id)
                if not can_use_ai:
                    return "عذراً، لقد تجاوزت حد استخدام الذكاء الاصطناعي لخطتك الحالية."
            
            # Generate AI response
            ai_response = await self.ai_service.process_query(
                query=incoming_message,
                user_id=user_id,
                conversation_id=conversation_id,
                temperature=0.7,
                max_tokens=500
            )
            
            # Auto-send if requested
            if auto_send and ai_response.response:
                await self.send_message(
                    user_id=user_id,
                    to_phone=conversation.phone_number,
                    message_content=ai_response.response,
                    conversation_id=conversation_id
                )
            
            return ai_response.response
            
        except Exception as e:
            self.logger.error(f"Error generating AI reply: {str(e)}")
            return "عذراً، حدث خطأ أثناء معالجة رسالتك."
    
    async def get_connection_status(
        self,
        user_id: int
    ) -> WhatsAppConnectionResponse:
        """Get WhatsApp connection status for user"""
        from app.models.whatsapp import WhatsAppConnection, ConnectionStatus
        
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Get connection from database
            stmt = select(WhatsAppConnection).where(WhatsAppConnection.user_id == user_id)
            result = await self.db.execute(stmt)
            connection = result.scalar_one_or_none()
            
            if not connection:
                from app.schemas.whatsapp import ConnectionStatusEnum
                return WhatsAppConnectionResponse(
                    user_id=user_id,
                    status=ConnectionStatusEnum.DISCONNECTED,
                    phone_number=None,
                    connected_at=None,
                    last_seen=None,
                    qr_code=None
                )
            
            # Check actual connection status with WhatsApp API
            api_status = await self.whatsapp_client.get_connection_status(
                connection.whatsapp_business_account_id
            )
            
            # Update status if changed
            if api_status != connection.status:
                connection.status = api_status
                connection.updated_at = datetime.utcnow()
                await self.db.commit()
            
            # Convert model enum to schema enum
            from app.schemas.whatsapp import ConnectionStatusEnum
            status_mapping = {
                "pending": ConnectionStatusEnum.PENDING,
                "connecting": ConnectionStatusEnum.CONNECTING,
                "connected": ConnectionStatusEnum.CONNECTED,
                "disconnected": ConnectionStatusEnum.DISCONNECTED,
                "error": ConnectionStatusEnum.ERROR,
                "expired": ConnectionStatusEnum.EXPIRED
            }
            
            return WhatsAppConnectionResponse(
                user_id=user_id,
                status=status_mapping.get(connection.status.value, ConnectionStatusEnum.DISCONNECTED),
                phone_number=connection.phone_number,
                whatsapp_business_account_id=connection.whatsapp_business_account_id,
                connected_at=connection.connected_at,
                last_seen=connection.last_seen,
                qr_code=None
            )
            
        except Exception as e:
            self.logger.error(f"Error getting connection status: {str(e)}")
            raise
    
    async def generate_qr_code(
        self,
        user_id: int
    ) -> WhatsAppQRResponse:
        """Generate QR code for WhatsApp connection"""
        from app.models.whatsapp import WhatsAppConnection, ConnectionStatus
        
        try:
            # Generate QR code via WhatsApp API
            qr_response = await self.whatsapp_client.generate_qr_code()
            
            # Store or update connection record
            if self.db:
                await self._update_connection_record(
                    user_id=user_id,
                    qr_code=qr_response['qr_code'],
                    status=ConnectionStatus.PENDING
                )
            
            return WhatsAppQRResponse(
                qr_code=qr_response['qr_code'],
                expires_at=datetime.utcnow() + timedelta(minutes=5),
                status="pending"
            )
            
        except Exception as e:
            self.logger.error(f"Error generating QR code: {str(e)}")
            raise
    
    async def get_contacts(
        self,
        user_id: int,
        limit: int = 50
    ) -> List[WhatsAppContactResponse]:
        """Get WhatsApp contacts"""
        from app.models.whatsapp import WhatsAppConnection, ConnectionStatus
        
        try:
            # Get connection
            connection = await self._get_user_connection(user_id)
            if not connection or connection.status != ConnectionStatus.CONNECTED:
                return []
            
            # Get contacts from WhatsApp API
            contacts_data = await self.whatsapp_client.get_contacts(
                business_account_id=connection.whatsapp_business_account_id,
                limit=limit
            )
            
            contacts = []
            for contact_data in contacts_data:
                contacts.append(
                    WhatsAppContactResponse(
                        phone_number=contact_data.get('phone_number'),
                        name=contact_data.get('name'),
                        profile_picture=contact_data.get('profile_picture'),
                        last_seen=contact_data.get('last_seen'),
                        is_business=contact_data.get('is_business', False)
                    )
                )
            
            return contacts
            
        except Exception as e:
            self.logger.error(f"Error getting contacts: {str(e)}")
            raise
    
    async def download_media(
        self,
        media_id: str,
        user_id: int
    ) -> Dict[str, Any]:
        """Download media from WhatsApp"""
        try:
            # Get connection
            connection = await self._get_user_connection(user_id)
            if not connection:
                raise ValueError("No WhatsApp connection found")
            
            # Download media
            media_data = await self.whatsapp_client.download_media(media_id)
            
            return {
                "media_id": media_id,
                "url": media_data.get('url'),
                "mime_type": media_data.get('mime_type'),
                "file_size": media_data.get('file_size'),
                "downloaded_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error downloading media: {str(e)}")
            raise
    
    async def send_broadcast(
        self,
        user_id: int,
        broadcast_request: WhatsAppBroadcastRequest
    ) -> WhatsAppBroadcastResponse:
        """Send broadcast message to multiple recipients"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Check subscription limits
            if self.subscription_service:
                can_send = await self.subscription_service.check_broadcast_limit(
                    user_id, len(broadcast_request.recipients)
                )
                if not can_send:
                    raise ValueError("Broadcast limit exceeded for current subscription")
            
            sent_messages = []
            failed_messages = []
            
            # Send to each recipient
            for recipient in broadcast_request.recipients:
                try:
                    response = await self.send_message(
                        user_id=user_id,
                        to_phone=recipient,
                        message_content=broadcast_request.message,
                        message_type=broadcast_request.message_type
                    )
                    sent_messages.append({
                        "phone_number": recipient,
                        "message_id": response.message_id,
                        "status": "sent"
                    })
                except Exception as e:
                    failed_messages.append({
                        "phone_number": recipient,
                        "error": str(e)
                    })
            
            return WhatsAppBroadcastResponse(
                broadcast_id=f"broadcast_{int(time.time())}",
                total_recipients=len(broadcast_request.recipients),
                sent_count=len(sent_messages),
                failed_count=len(failed_messages),
                sent_messages=sent_messages,
                failed_messages=failed_messages,
                created_at=datetime.utcnow()
            )
            
        except Exception as e:
            self.logger.error(f"Error sending broadcast: {str(e)}")
            raise
    
    async def toggle_ai_auto_reply(
        self,
        conversation_id: int,
        user_id: int,
        enabled: bool
    ) -> bool:
        """Toggle AI auto-reply for conversation"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            conversation = await self._get_conversation(conversation_id, user_id)
            if not conversation:
                raise ValueError("Conversation not found")
            
            conversation.ai_enabled = enabled
            conversation.updated_at = datetime.utcnow()
            
            await self.db.commit()
            
            return enabled
            
        except Exception as e:
            self.logger.error(f"Error toggling AI auto-reply: {str(e)}")
            raise
    
    # Private helper methods
    async def _process_message_webhook(self, webhook_value: Dict[str, Any]):
        """Process incoming message webhook"""
        try:
            messages = webhook_value.get('messages', [])
            
            for message_data in messages:
                await self._process_incoming_message(message_data)
                
        except Exception as e:
            self.logger.error(f"Error processing message webhook: {str(e)}")
    
    async def _process_status_webhook(self, webhook_value: Dict[str, Any]):
        """Process message status webhook"""
        try:
            statuses = webhook_value.get('statuses', [])
            
            for status_data in statuses:
                await self._update_message_status(status_data)
                
        except Exception as e:
            self.logger.error(f"Error processing status webhook: {str(e)}")
    
    async def _process_incoming_message(self, message_data: Dict[str, Any]):
        """Process single incoming message"""
        if not self.db:
            return
        
        try:
            # Extract message info
            whatsapp_message_id = message_data.get('id')
            from_phone = message_data.get('from')
            message_type = MessageType(message_data.get('type', 'text'))
            timestamp = datetime.fromtimestamp(int(message_data.get('timestamp', 0)))
            
            # Extract content based on message type
            content = ""
            media_url = None
            
            if message_type == MessageType.TEXT:
                content = message_data.get('text', {}).get('body', '')
            elif message_type == MessageType.IMAGE:
                image_data = message_data.get('image', {})
                content = image_data.get('caption', 'Image')
                media_url = image_data.get('id')  # Media ID for download
            elif message_type == MessageType.AUDIO:
                content = "Voice message"
                media_url = message_data.get('audio', {}).get('id')
            elif message_type == MessageType.DOCUMENT:
                doc_data = message_data.get('document', {})
                content = f"Document: {doc_data.get('filename', 'Unknown')}"
                media_url = doc_data.get('id')
            
            # Find user by phone number (this would need proper implementation)
            user_id = await self._find_user_by_phone(from_phone)
            if not user_id:
                self.logger.warning(f"No user found for phone number: {from_phone}")
                return
            
            # Get or create conversation
            conversation = await self._get_or_create_conversation(user_id, from_phone)
            
            # Store message
            message = Message(
                conversation_id=conversation.id,
                whatsapp_message_id=whatsapp_message_id,
                content=content,
                message_type=message_type,
                direction=MessageDirection.INCOMING,
                status=MessageStatus.RECEIVED,
                media_url=media_url,
                created_at=timestamp,
                updated_at=datetime.utcnow()
            )
            
            self.db.add(message)
            await self.db.commit()
            await self.db.refresh(message)
            
            # Generate AI reply if enabled
            if conversation.ai_enabled and message_type == MessageType.TEXT:
                await self.generate_ai_reply(
                    conversation_id=conversation.id,
                    user_id=user_id,
                    incoming_message=content,
                    auto_send=True
                )
            
        except Exception as e:
            self.logger.error(f"Error processing incoming message: {str(e)}")
    
    async def _update_message_status(self, status_data: Dict[str, Any]):
        """Update message status from webhook"""
        if not self.db:
            return
        
        try:
            message_id = status_data.get('id')
            status = status_data.get('status')
            
            # Map WhatsApp status to our enum
            status_mapping = {
                'sent': MessageStatus.SENT,
                'delivered': MessageStatus.DELIVERED,
                'read': MessageStatus.READ,
                'failed': MessageStatus.FAILED
            }
            
            new_status = status_mapping.get(status)
            if not new_status:
                return
            
            # Update message in database
            stmt = select(Message).where(Message.whatsapp_message_id == message_id)
            result = await self.db.execute(stmt)
            message = result.scalar_one_or_none()
            
            if message:
                message.status = new_status
                message.updated_at = datetime.utcnow()
                await self.db.commit()
            
        except Exception as e:
            self.logger.error(f"Error updating message status: {str(e)}")
    
    async def _get_or_create_conversation(
        self,
        user_id: int,
        phone_number: str
    ) -> Conversation:
        """Get existing conversation or create new one"""
        if not self.db:
            raise ValueError("Database session required")
        
        # Try to find existing conversation
        stmt = select(Conversation).where(
            and_(
                Conversation.user_id == user_id,
                Conversation.phone_number == phone_number
            )
        )
        result = await self.db.execute(stmt)
        conversation = result.scalar_one_or_none()
        
        if not conversation:
            # Create new conversation
            conversation = Conversation(
                user_id=user_id,
                phone_number=phone_number,
                title=f"Chat with {phone_number}",
                ai_enabled=True,  # Default to enabled
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(conversation)
            await self.db.commit()
            await self.db.refresh(conversation)
        
        return conversation
    
    async def _get_conversation(
        self,
        conversation_id: int,
        user_id: int
    ) -> Optional[Conversation]:
        """Get conversation by ID and user"""
        if not self.db:
            return None
        
        stmt = select(Conversation).where(
            and_(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def _get_user_connection(self, user_id: int) -> Optional[WhatsAppConnection]:
        """Get user's WhatsApp connection"""
        from app.models.whatsapp import WhatsAppConnection, ConnectionStatus
        
        if not self.db:
            return None
        
        stmt = select(WhatsAppConnection).where(WhatsAppConnection.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def _update_connection_record(
        self,
        user_id: int,
        qr_code: Optional[str] = None,
        status: Optional[ConnectionStatus] = None,
        phone_number: Optional[str] = None,
        business_account_id: Optional[str] = None
    ):
        """Update or create connection record"""
        from app.models.whatsapp import WhatsAppConnection, ConnectionStatus
        
        if not self.db:
            return
        
        # Get existing connection
        connection = await self._get_user_connection(user_id)
        
        if connection:
            # Update existing
            if qr_code is not None:
                connection.qr_code = qr_code
            if status is not None:
                connection.status = status
            if phone_number is not None:
                connection.phone_number = phone_number
            if business_account_id is not None:
                connection.whatsapp_business_account_id = business_account_id
            
            connection.updated_at = datetime.utcnow()
        else:
            # Create new
            connection = WhatsAppConnection(
                user_id=user_id,
                status=status or ConnectionStatus.PENDING,
                qr_code=qr_code,
                phone_number=phone_number,
                whatsapp_business_account_id=business_account_id,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            self.db.add(connection)
        
        await self.db.commit()
    
    async def _find_user_by_phone(self, phone_number: str) -> Optional[int]:
        """Find user ID by phone number"""
        if not self.db:
            return None
        
        try:
            # This would need to be implemented based on how you store user phone numbers
            # For now, return None
            return None
            
        except Exception as e:
            self.logger.error(f"Error finding user by phone: {str(e)}")
            return None