#!/usr/bin/env python3
"""
Conversation Service
Handles conversation and message management
"""

import asyncio
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc, or_, update, delete
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.conversation import Conversation
from app.models.message import (
    Message, MessageType, MessageDirection, MessageStatus
)
from app.models.user import User
from app.schemas.conversation import (
    ConversationResponse,
    ConversationCreate,
    ConversationUpdate,
    ConversationStatsResponse,
    ConversationListResponse
)
from app.schemas.message import (
    MessageResponse,
    MessageCreate
)

settings = get_settings()
logger = get_logger(__name__)


class ConversationService:
    """Service for conversation and message management"""
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self.settings = settings
        self.logger = logger
    
    async def get_user_conversations(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
        search: Optional[str] = None
    ) -> ConversationListResponse:
        """Get user's conversations with pagination and search"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Build base query
            filters = [Conversation.user_id == user_id]
            
            # Add search filter
            if search:
                search_filter = or_(
                    Conversation.title.ilike(f"%{search}%"),
                    Conversation.phone_number.ilike(f"%{search}%")
                )
                filters.append(search_filter)
            
            # Get total count
            count_stmt = select(func.count(Conversation.id)).where(and_(*filters))
            count_result = await self.db.execute(count_stmt)
            total = count_result.scalar() or 0
            
            # Get conversations with last message
            stmt = (
                select(Conversation)
                .options(selectinload(Conversation.messages.limit(1)))
                .where(and_(*filters))
                .order_by(desc(Conversation.updated_at))
                .limit(limit)
                .offset(offset)
            )
            result = await self.db.execute(stmt)
            conversations = result.scalars().all()
            
            # Convert to response format
            conversation_responses = []
            for conv in conversations:
                # Get message count
                msg_count_stmt = select(func.count(Message.id)).where(
                    Message.conversation_id == conv.id
                )
                msg_count_result = await self.db.execute(msg_count_stmt)
                message_count = msg_count_result.scalar() or 0
                
                # Get last message
                last_msg_stmt = (
                    select(Message)
                    .where(Message.conversation_id == conv.id)
                    .order_by(desc(Message.created_at))
                    .limit(1)
                )
                last_msg_result = await self.db.execute(last_msg_stmt)
                last_message = last_msg_result.scalar_one_or_none()
                
                conversation_responses.append(
                    ConversationResponse(
                        id=conv.id,
                        user_id=conv.user_id,
                        phone_number=conv.phone_number,
                        title=conv.title,
                        ai_enabled=conv.ai_enabled,
                        message_count=message_count,
                        last_message_content=last_message.content if last_message else None,
                        last_message_at=last_message.created_at if last_message else None,
                        created_at=conv.created_at,
                        updated_at=conv.updated_at
                    )
                )
            
            return ConversationListResponse(
                conversations=conversation_responses,
                total=total,
                limit=limit,
                offset=offset
            )
            
        except Exception as e:
            self.logger.error(f"Error getting user conversations: {str(e)}")
            raise
    
    async def get_conversation(
        self,
        conversation_id: int,
        user_id: int
    ) -> Optional[ConversationResponse]:
        """Get specific conversation by ID"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            stmt = select(Conversation).where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id
                )
            )
            result = await self.db.execute(stmt)
            conversation = result.scalar_one_or_none()
            
            if not conversation:
                return None
            
            # Get message count
            msg_count_stmt = select(func.count(Message.id)).where(
                Message.conversation_id == conversation_id
            )
            msg_count_result = await self.db.execute(msg_count_stmt)
            message_count = msg_count_result.scalar() or 0
            
            # Get last message
            last_msg_stmt = (
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(desc(Message.created_at))
                .limit(1)
            )
            last_msg_result = await self.db.execute(last_msg_stmt)
            last_message = last_msg_result.scalar_one_or_none()
            
            return ConversationResponse(
                id=conversation.id,
                user_id=conversation.user_id,
                phone_number=conversation.phone_number,
                title=conversation.title,
                ai_enabled=conversation.ai_enabled,
                message_count=message_count,
                last_message_content=last_message.content if last_message else None,
                last_message_at=last_message.created_at if last_message else None,
                created_at=conversation.created_at,
                updated_at=conversation.updated_at
            )
            
        except Exception as e:
            self.logger.error(f"Error getting conversation: {str(e)}")
            raise
    
    async def create_conversation(
        self,
        user_id: int,
        request: ConversationCreate
    ) -> ConversationResponse:
        """Create new conversation"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Check if conversation already exists with this phone number
            existing_stmt = select(Conversation).where(
                and_(
                    Conversation.user_id == user_id,
                    Conversation.phone_number == request.phone_number
                )
            )
            existing_result = await self.db.execute(existing_stmt)
            existing_conversation = existing_result.scalar_one_or_none()
            
            if existing_conversation:
                raise ValueError("Conversation with this phone number already exists")
            
            # Create conversation
            conversation = Conversation(
                user_id=user_id,
                phone_number=request.phone_number,
                title=request.title or f"Chat with {request.phone_number}",
                ai_enabled=request.ai_enabled if request.ai_enabled is not None else True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(conversation)
            await self.db.commit()
            await self.db.refresh(conversation)
            
            return ConversationResponse(
                id=conversation.id,
                user_id=conversation.user_id,
                phone_number=conversation.phone_number,
                title=conversation.title,
                ai_enabled=conversation.ai_enabled,
                message_count=0,
                last_message_content=None,
                last_message_at=None,
                created_at=conversation.created_at,
                updated_at=conversation.updated_at
            )
            
        except Exception as e:
            self.logger.error(f"Error creating conversation: {str(e)}")
            raise
    
    async def update_conversation(
        self,
        conversation_id: int,
        user_id: int,
        request: ConversationUpdate
    ) -> Optional[ConversationResponse]:
        """Update conversation"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Get conversation
            stmt = select(Conversation).where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id
                )
            )
            result = await self.db.execute(stmt)
            conversation = result.scalar_one_or_none()
            
            if not conversation:
                return None
            
            # Update fields
            update_data = request.dict(exclude_unset=True)
            
            for field, value in update_data.items():
                if hasattr(conversation, field):
                    setattr(conversation, field, value)
            
            conversation.updated_at = datetime.utcnow()
            
            await self.db.commit()
            await self.db.refresh(conversation)
            
            return await self.get_conversation(conversation_id, user_id)
            
        except Exception as e:
            self.logger.error(f"Error updating conversation: {str(e)}")
            raise
    
    async def delete_conversation(
        self,
        conversation_id: int,
        user_id: int
    ) -> bool:
        """Delete conversation and all its messages"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Verify ownership
            stmt = select(Conversation).where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id
                )
            )
            result = await self.db.execute(stmt)
            conversation = result.scalar_one_or_none()
            
            if not conversation:
                return False
            
            # Delete all messages first
            delete_messages_stmt = delete(Message).where(
                Message.conversation_id == conversation_id
            )
            await self.db.execute(delete_messages_stmt)
            
            # Delete conversation
            delete_conv_stmt = delete(Conversation).where(
                Conversation.id == conversation_id
            )
            await self.db.execute(delete_conv_stmt)
            
            await self.db.commit()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error deleting conversation: {str(e)}")
            raise
    
    async def get_conversation_messages(
        self,
        conversation_id: int,
        user_id: int,
        limit: int = 50,
        offset: int = 0,
        message_type: Optional[MessageType] = None
    ) -> List[MessageResponse]:
        """Get messages from conversation"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Verify conversation ownership
            conv_stmt = select(Conversation).where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id
                )
            )
            conv_result = await self.db.execute(conv_stmt)
            conversation = conv_result.scalar_one_or_none()
            
            if not conversation:
                raise ValueError("Conversation not found or access denied")
            
            # Build message query
            filters = [Message.conversation_id == conversation_id]
            
            if message_type:
                filters.append(Message.message_type == message_type)
            
            stmt = (
                select(Message)
                .where(and_(*filters))
                .order_by(desc(Message.created_at))
                .limit(limit)
                .offset(offset)
            )
            result = await self.db.execute(stmt)
            messages = result.scalars().all()
            
            return [
                MessageResponse(
                    id=message.id,
                    conversation_id=message.conversation_id,
                    whatsapp_message_id=message.whatsapp_message_id,
                    content=message.content,
                    message_type=message.message_type,
                    direction=message.direction,
                    status=message.status,
                    media_url=message.media_url,
                    metadata=message.metadata,
                    created_at=message.created_at,
                    updated_at=message.updated_at
                )
                for message in reversed(messages)  # Reverse to show oldest first
            ]
            
        except Exception as e:
            self.logger.error(f"Error getting conversation messages: {str(e)}")
            raise
    
    async def create_message(
        self,
        conversation_id: int,
        user_id: int,
        request: MessageCreate
    ) -> MessageResponse:
        """Create new message in conversation"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Verify conversation ownership
            conv_stmt = select(Conversation).where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id
                )
            )
            conv_result = await self.db.execute(conv_stmt)
            conversation = conv_result.scalar_one_or_none()
            
            if not conversation:
                raise ValueError("Conversation not found or access denied")
            
            # Create message
            message = Message(
                conversation_id=conversation_id,
                whatsapp_message_id=request.whatsapp_message_id,
                content=request.content,
                message_type=request.message_type,
                direction=request.direction,
                status=request.status or MessageStatus.SENT,
                media_url=request.media_url,
                metadata=request.metadata or {},
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(message)
            
            # Update conversation timestamp
            conversation.updated_at = datetime.utcnow()
            
            await self.db.commit()
            await self.db.refresh(message)
            
            return MessageResponse(
                id=message.id,
                conversation_id=message.conversation_id,
                whatsapp_message_id=message.whatsapp_message_id,
                content=message.content,
                message_type=message.message_type,
                direction=message.direction,
                status=message.status,
                media_url=message.media_url,
                metadata=message.metadata,
                created_at=message.created_at,
                updated_at=message.updated_at
            )
            
        except Exception as e:
            self.logger.error(f"Error creating message: {str(e)}")
            raise
    
    async def update_message_status(
        self,
        message_id: int,
        new_status: MessageStatus
    ) -> bool:
        """Update message status"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            stmt = (
                update(Message)
                .where(Message.id == message_id)
                .values(status=new_status, updated_at=datetime.utcnow())
            )
            result = await self.db.execute(stmt)
            await self.db.commit()
            
            return result.rowcount > 0
            
        except Exception as e:
            self.logger.error(f"Error updating message status: {str(e)}")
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
            stmt = (
                update(Conversation)
                .where(
                    and_(
                        Conversation.id == conversation_id,
                        Conversation.user_id == user_id
                    )
                )
                .values(ai_enabled=enabled, updated_at=datetime.utcnow())
            )
            result = await self.db.execute(stmt)
            await self.db.commit()
            
            return result.rowcount > 0
            
        except Exception as e:
            self.logger.error(f"Error toggling AI auto-reply: {str(e)}")
            raise
    
    async def get_conversation_stats(
        self,
        user_id: Optional[int] = None
    ) -> ConversationStatsResponse:
        """Get conversation statistics"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Base filters
            conv_filters = []
            msg_filters = []
            
            if user_id:
                conv_filters.append(Conversation.user_id == user_id)
                # For messages, we need to join with conversations
                msg_filters.append(Conversation.user_id == user_id)
            
            # Total conversations
            total_conv_stmt = select(func.count(Conversation.id))
            if conv_filters:
                total_conv_stmt = total_conv_stmt.where(and_(*conv_filters))
            
            total_conv_result = await self.db.execute(total_conv_stmt)
            total_conversations = total_conv_result.scalar() or 0
            
            # Active conversations (with messages in last 30 days)
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            active_conv_stmt = (
                select(func.count(func.distinct(Conversation.id)))
                .select_from(Conversation)
                .join(Message, Message.conversation_id == Conversation.id)
                .where(Message.created_at >= thirty_days_ago)
            )
            if conv_filters:
                active_conv_stmt = active_conv_stmt.where(and_(*conv_filters))
            
            active_conv_result = await self.db.execute(active_conv_stmt)
            active_conversations = active_conv_result.scalar() or 0
            
            # Total messages
            total_msg_stmt = select(func.count(Message.id))
            if msg_filters:
                total_msg_stmt = (
                    total_msg_stmt
                    .select_from(Message)
                    .join(Conversation, Conversation.id == Message.conversation_id)
                    .where(and_(*msg_filters))
                )
            
            total_msg_result = await self.db.execute(total_msg_stmt)
            total_messages = total_msg_result.scalar() or 0
            
            # Messages this month
            current_month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            monthly_msg_stmt = (
                select(func.count(Message.id))
                .where(Message.created_at >= current_month)
            )
            if msg_filters:
                monthly_msg_stmt = (
                    monthly_msg_stmt
                    .select_from(Message)
                    .join(Conversation, Conversation.id == Message.conversation_id)
                    .where(and_(*msg_filters))
                )
            
            monthly_msg_result = await self.db.execute(monthly_msg_stmt)
            messages_this_month = monthly_msg_result.scalar() or 0
            
            # AI-enabled conversations
            ai_enabled_stmt = select(func.count(Conversation.id)).where(
                Conversation.ai_enabled == True
            )
            if conv_filters:
                ai_enabled_stmt = ai_enabled_stmt.where(and_(*conv_filters))
            
            ai_enabled_result = await self.db.execute(ai_enabled_stmt)
            ai_enabled_conversations = ai_enabled_result.scalar() or 0
            
            return ConversationStatsResponse(
                total_conversations=total_conversations,
                active_conversations=active_conversations,
                total_messages=total_messages,
                messages_this_month=messages_this_month,
                ai_enabled_conversations=ai_enabled_conversations,
                average_messages_per_conversation=round(
                    total_messages / max(total_conversations, 1), 2
                )
            )
            
        except Exception as e:
            self.logger.error(f"Error getting conversation stats: {str(e)}")
            raise
    
    async def search_messages(
        self,
        user_id: int,
        query: str,
        conversation_id: Optional[int] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[MessageResponse]:
        """Search messages by content"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Build query
            stmt = (
                select(Message)
                .join(Conversation, Conversation.id == Message.conversation_id)
                .where(Conversation.user_id == user_id)
                .where(Message.content.ilike(f"%{query}%"))
            )
            
            if conversation_id:
                stmt = stmt.where(Message.conversation_id == conversation_id)
            
            stmt = (
                stmt
                .order_by(desc(Message.created_at))
                .limit(limit)
                .offset(offset)
            )
            
            result = await self.db.execute(stmt)
            messages = result.scalars().all()
            
            return [
                MessageResponse(
                    id=message.id,
                    conversation_id=message.conversation_id,
                    whatsapp_message_id=message.whatsapp_message_id,
                    content=message.content,
                    message_type=message.message_type,
                    direction=message.direction,
                    status=message.status,
                    media_url=message.media_url,
                    metadata=message.metadata,
                    created_at=message.created_at,
                    updated_at=message.updated_at
                )
                for message in messages
            ]
            
        except Exception as e:
            self.logger.error(f"Error searching messages: {str(e)}")
            raise
    
    async def get_message_analytics(
        self,
        user_id: Optional[int] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """Get message analytics"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # Base query filters
            filters = [Message.created_at >= start_date]
            
            if user_id:
                filters.append(Conversation.user_id == user_id)
            
            # Messages by direction
            direction_stmt = (
                select(
                    Message.direction,
                    func.count(Message.id).label('count')
                )
                .select_from(Message)
                .join(Conversation, Conversation.id == Message.conversation_id)
                .where(and_(*filters))
                .group_by(Message.direction)
            )
            
            direction_result = await self.db.execute(direction_stmt)
            direction_stats = {row.direction.value: row.count for row in direction_result}
            
            # Messages by type
            type_stmt = (
                select(
                    Message.message_type,
                    func.count(Message.id).label('count')
                )
                .select_from(Message)
                .join(Conversation, Conversation.id == Message.conversation_id)
                .where(and_(*filters))
                .group_by(Message.message_type)
            )
            
            type_result = await self.db.execute(type_stmt)
            type_stats = {row.message_type.value: row.count for row in type_result}
            
            # Daily message counts
            daily_stmt = (
                select(
                    func.date(Message.created_at).label('date'),
                    func.count(Message.id).label('count')
                )
                .select_from(Message)
                .join(Conversation, Conversation.id == Message.conversation_id)
                .where(and_(*filters))
                .group_by(func.date(Message.created_at))
                .order_by(func.date(Message.created_at))
            )
            
            daily_result = await self.db.execute(daily_stmt)
            daily_stats = [
                {"date": row.date.isoformat(), "count": row.count}
                for row in daily_result
            ]
            
            return {
                "period_days": days,
                "direction_stats": direction_stats,
                "type_stats": type_stats,
                "daily_stats": daily_stats,
                "total_messages": sum(direction_stats.values())
            }
            
        except Exception as e:
            self.logger.error(f"Error getting message analytics: {str(e)}")
            raise