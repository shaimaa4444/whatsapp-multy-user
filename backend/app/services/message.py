#!/usr/bin/env python3
"""
Message Service
Handles message CRUD operations, search, and bulk operations
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import and_, or_, func, desc, select, update, delete
from sqlalchemy.orm import selectinload

from ..core.config import settings
from ..core.logging import get_logger
from ..models.message import Message
from ..models.conversation import Conversation
from ..models.user import User
from ..schemas.message import (
    MessageCreate, MessageUpdate, MessageResponse,
    MessageListResponse, MessageStatsResponse,
    MessageSearchRequest, MessageSearchResponse,
    MessageType, MessageDirection, MessageStatus, MessageSender
)
from ..core.exceptions import (
    RecordNotFoundError,
    ValidationError,
    AuthorizationError
)

logger = get_logger(__name__)

class MessageService:
    """Service for message management"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.logger = logger
    
    async def get_user_messages(
        self,
        user_id: UUID,
        conversation_id: Optional[UUID] = None,
        message_type: Optional[MessageType] = None,
        direction: Optional[MessageDirection] = None,
        status: Optional[MessageStatus] = None,
        sender: Optional[MessageSender] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        page: int = 1,
        size: int = 20
    ) -> Tuple[List[MessageResponse], int]:
        """Get user messages with filtering and pagination"""
        try:
            # Build query
            query = select(Message).join(Conversation).where(
                Conversation.user_id == user_id
            )
            
            # Apply filters
            if conversation_id:
                query = query.where(Message.conversation_id == conversation_id)
            if message_type:
                query = query.where(Message.message_type == message_type)
            if direction:
                query = query.where(Message.direction == direction)
            if status:
                query = query.where(Message.status == status)
            if sender:
                query = query.where(Message.sender == sender)
            if start_date:
                query = query.where(Message.created_at >= start_date)
            if end_date:
                query = query.where(Message.created_at <= end_date)
            
            # Get total count
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await self.db.execute(count_query)
            total = total_result.scalar()
            
            # Apply pagination and ordering
            query = query.order_by(desc(Message.created_at))
            query = query.offset((page - 1) * size).limit(size)
            
            # Execute query
            result = await self.db.execute(query)
            messages = result.scalars().all()
            
            # Convert to response models
            message_responses = [
                MessageResponse.from_orm(message) for message in messages
            ]
            
            return message_responses, total
            
        except Exception as e:
            self.logger.error(f"Error getting user messages: {str(e)}")
            raise ValidationError(f"Failed to get messages: {str(e)}")
    
    async def create(self, message_data: MessageCreate, user_id: UUID) -> MessageResponse:
        """Create a new message"""
        try:
            # Verify conversation exists and user has access
            conversation_query = select(Conversation).where(
                and_(
                    Conversation.id == message_data.conversation_id,
                    Conversation.user_id == user_id
                )
            )
            conversation_result = await self.db.execute(conversation_query)
            conversation = conversation_result.scalar_one_or_none()
            
            if not conversation:
                raise RecordNotFoundError("Conversation not found")
            
            # Create message
            message = Message(
                **message_data.dict(),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(message)
            await self.db.commit()
            await self.db.refresh(message)
            
            self.logger.info(f"Message created: {message.id}")
            return MessageResponse.from_orm(message)
            
        except RecordNotFoundError:
            raise
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error creating message: {str(e)}")
            raise ValidationError(f"Failed to create message: {str(e)}")
    
    async def get_by_id(self, message_id: UUID, user_id: UUID) -> MessageResponse:
        """Get message by ID"""
        try:
            query = select(Message).join(Conversation).where(
                and_(
                    Message.id == message_id,
                    Conversation.user_id == user_id
                )
            )
            
            result = await self.db.execute(query)
            message = result.scalar_one_or_none()
            
            if not message:
                raise RecordNotFoundError(f"Message {message_id} not found")
            
            return MessageResponse.from_orm(message)
            
        except RecordNotFoundError:
            raise
        except Exception as e:
            self.logger.error(f"Error getting message {message_id}: {str(e)}")
            raise ValidationError(f"Failed to get message: {str(e)}")
    
    async def update(
        self, 
        message_id: UUID, 
        update_data: MessageUpdate, 
        user_id: UUID
    ) -> MessageResponse:
        """Update message"""
        try:
            # Get message with user verification
            query = select(Message).join(Conversation).where(
                and_(
                    Message.id == message_id,
                    Conversation.user_id == user_id
                )
            )
            
            result = await self.db.execute(query)
            message = result.scalar_one_or_none()
            
            if not message:
                raise RecordNotFoundError(f"Message {message_id} not found")
            
            # Update message
            update_dict = update_data.dict(exclude_unset=True)
            update_dict['updated_at'] = datetime.utcnow()
            
            for field, value in update_dict.items():
                setattr(message, field, value)
            
            await self.db.commit()
            await self.db.refresh(message)
            
            self.logger.info(f"Message updated: {message_id}")
            return MessageResponse.from_orm(message)
            
        except RecordNotFoundError:
            raise
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error updating message {message_id}: {str(e)}")
            raise ValidationError(f"Failed to update message: {str(e)}")
    
    async def soft_delete(self, message_id: UUID, user_id: UUID) -> bool:
        """Soft delete message"""
        try:
            # Get message with user verification
            query = select(Message).join(Conversation).where(
                and_(
                    Message.id == message_id,
                    Conversation.user_id == user_id
                )
            )
            
            result = await self.db.execute(query)
            message = result.scalar_one_or_none()
            
            if not message:
                raise RecordNotFoundError(f"Message {message_id} not found")
            
            # Soft delete
            message.status = MessageStatus.DELETED
            message.updated_at = datetime.utcnow()
            
            await self.db.commit()
            
            self.logger.info(f"Message soft deleted: {message_id}")
            return True
            
        except RecordNotFoundError:
            raise
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error deleting message {message_id}: {str(e)}")
            raise ValidationError(f"Failed to delete message: {str(e)}")
    
    async def search_messages(
        self,
        search_request: MessageSearchRequest,
        user_id: UUID
    ) -> Tuple[List[MessageResponse], int]:
        """Search messages"""
        try:
            # Build base query
            query = select(Message).join(Conversation).where(
                Conversation.user_id == user_id
            )
            
            # Apply search filters
            if search_request.query:
                query = query.where(
                    Message.content.ilike(f"%{search_request.query}%")
                )
            
            if search_request.conversation_id:
                query = query.where(
                    Message.conversation_id == search_request.conversation_id
                )
            
            if search_request.message_type:
                query = query.where(
                    Message.message_type == search_request.message_type
                )
            
            if search_request.direction:
                query = query.where(
                    Message.direction == search_request.direction
                )
            
            if search_request.sender:
                query = query.where(
                    Message.sender == search_request.sender
                )
            
            if search_request.start_date:
                query = query.where(
                    Message.created_at >= search_request.start_date
                )
            
            if search_request.end_date:
                query = query.where(
                    Message.created_at <= search_request.end_date
                )
            
            # Get total count
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await self.db.execute(count_query)
            total = total_result.scalar()
            
            # Apply pagination and ordering
            query = query.order_by(desc(Message.created_at))
            query = query.offset(
                (search_request.page - 1) * search_request.size
            ).limit(search_request.size)
            
            # Execute query
            result = await self.db.execute(query)
            messages = result.scalars().all()
            
            # Convert to response models
            message_responses = [
                MessageResponse.from_orm(message) for message in messages
            ]
            
            return message_responses, total
            
        except Exception as e:
            self.logger.error(f"Error searching messages: {str(e)}")
            raise ValidationError(f"Failed to search messages: {str(e)}")
    
    async def bulk_mark_read(
        self, 
        message_ids: List[UUID], 
        user_id: UUID
    ) -> int:
        """Bulk mark messages as read"""
        try:
            # Update messages
            query = (
                update(Message)
                .where(
                    and_(
                        Message.id.in_(message_ids),
                        Message.conversation_id.in_(
                            select(Conversation.id).where(
                                Conversation.user_id == user_id
                            )
                        )
                    )
                )
                .values(
                    status=MessageStatus.READ,
                    updated_at=datetime.utcnow()
                )
            )
            
            result = await self.db.execute(query)
            await self.db.commit()
            
            updated_count = result.rowcount
            self.logger.info(f"Bulk marked {updated_count} messages as read")
            
            return updated_count
            
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error bulk marking messages as read: {str(e)}")
            raise ValidationError(f"Failed to mark messages as read: {str(e)}")
    
    async def get_user_message_stats(
        self, 
        user_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> MessageStatsResponse:
        """Get user message statistics"""
        try:
            # Build base query
            query = select(Message).join(Conversation).where(
                Conversation.user_id == user_id
            )
            
            # Apply date filters
            if start_date:
                query = query.where(Message.created_at >= start_date)
            if end_date:
                query = query.where(Message.created_at <= end_date)
            
            # Get total messages
            total_query = select(func.count()).select_from(query.subquery())
            total_result = await self.db.execute(total_query)
            total_messages = total_result.scalar()
            
            # Get messages by direction
            inbound_query = query.where(Message.direction == MessageDirection.INBOUND)
            inbound_count_query = select(func.count()).select_from(inbound_query.subquery())
            inbound_result = await self.db.execute(inbound_count_query)
            inbound_messages = inbound_result.scalar()
            
            outbound_query = query.where(Message.direction == MessageDirection.OUTBOUND)
            outbound_count_query = select(func.count()).select_from(outbound_query.subquery())
            outbound_result = await self.db.execute(outbound_count_query)
            outbound_messages = outbound_result.scalar()
            
            # Get messages by sender
            ai_query = query.where(Message.sender == MessageSender.AI)
            ai_count_query = select(func.count()).select_from(ai_query.subquery())
            ai_result = await self.db.execute(ai_count_query)
            ai_messages = ai_result.scalar()
            
            return MessageStatsResponse(
                total_messages=total_messages,
                inbound_messages=inbound_messages,
                outbound_messages=outbound_messages,
                ai_messages=ai_messages,
                period_start=start_date,
                period_end=end_date
            )
            
        except Exception as e:
            self.logger.error(f"Error getting user message stats: {str(e)}")
            raise ValidationError(f"Failed to get message stats: {str(e)}")
    
    async def get_conversation_messages(
        self,
        conversation_id: UUID,
        user_id: UUID,
        page: int = 1,
        size: int = 50
    ) -> Tuple[List[MessageResponse], int]:
        """Get messages for a specific conversation"""
        try:
            # Verify conversation access
            conversation_query = select(Conversation).where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id
                )
            )
            conversation_result = await self.db.execute(conversation_query)
            conversation = conversation_result.scalar_one_or_none()
            
            if not conversation:
                raise RecordNotFoundError("Conversation not found")
            
            # Get messages
            query = select(Message).where(
                Message.conversation_id == conversation_id
            )
            
            # Get total count
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await self.db.execute(count_query)
            total = total_result.scalar()
            
            # Apply pagination and ordering
            query = query.order_by(Message.created_at)
            query = query.offset((page - 1) * size).limit(size)
            
            # Execute query
            result = await self.db.execute(query)
            messages = result.scalars().all()
            
            # Convert to response models
            message_responses = [
                MessageResponse.from_orm(message) for message in messages
            ]
            
            return message_responses, total
            
        except RecordNotFoundError:
            raise
        except Exception as e:
            self.logger.error(f"Error getting conversation messages: {str(e)}")
            raise ValidationError(f"Failed to get conversation messages: {str(e)}")
    
    async def create_ai_message(
        self,
        conversation_id: UUID,
        content: str,
        user_id: UUID,
        metadata: Optional[Dict[str, Any]] = None
    ) -> MessageResponse:
        """Create an AI-generated message"""
        try:
            # Verify conversation access
            conversation_query = select(Conversation).where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id
                )
            )
            conversation_result = await self.db.execute(conversation_query)
            conversation = conversation_result.scalar_one_or_none()
            
            if not conversation:
                raise RecordNotFoundError("Conversation not found")
            
            # Create AI message
            message = Message(
                conversation_id=conversation_id,
                content=content,
                message_type=MessageType.TEXT,
                direction=MessageDirection.OUTBOUND,
                sender=MessageSender.AI,
                status=MessageStatus.SENT,
                metadata=metadata or {},
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(message)
            await self.db.commit()
            await self.db.refresh(message)
            
            self.logger.info(f"AI message created: {message.id}")
            return MessageResponse.from_orm(message)
            
        except RecordNotFoundError:
            raise
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error creating AI message: {str(e)}")
            raise ValidationError(f"Failed to create AI message: {str(e)}")
    
    # Admin methods
    async def get_all_messages(
        self,
        page: int = 1,
        size: int = 20,
        user_id: Optional[UUID] = None,
        conversation_id: Optional[UUID] = None
    ) -> Tuple[List[MessageResponse], int]:
        """Get all messages (admin only)"""
        try:
            query = select(Message)
            
            # Apply filters
            if user_id:
                query = query.join(Conversation).where(
                    Conversation.user_id == user_id
                )
            if conversation_id:
                query = query.where(Message.conversation_id == conversation_id)
            
            # Get total count
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await self.db.execute(count_query)
            total = total_result.scalar()
            
            # Apply pagination and ordering
            query = query.order_by(desc(Message.created_at))
            query = query.offset((page - 1) * size).limit(size)
            
            # Execute query
            result = await self.db.execute(query)
            messages = result.scalars().all()
            
            # Convert to response models
            message_responses = [
                MessageResponse.from_orm(message) for message in messages
            ]
            
            return message_responses, total
            
        except Exception as e:
            self.logger.error(f"Error getting all messages: {str(e)}")
            raise ValidationError(f"Failed to get messages: {str(e)}")
    
    async def get_global_message_stats(self) -> MessageStatsResponse:
        """Get global message statistics (admin only)"""
        try:
            # Get total messages
            total_query = select(func.count(Message.id))
            total_result = await self.db.execute(total_query)
            total_messages = total_result.scalar()
            
            # Get messages by direction
            inbound_query = select(func.count(Message.id)).where(
                Message.direction == MessageDirection.INBOUND
            )
            inbound_result = await self.db.execute(inbound_query)
            inbound_messages = inbound_result.scalar()
            
            outbound_query = select(func.count(Message.id)).where(
                Message.direction == MessageDirection.OUTBOUND
            )
            outbound_result = await self.db.execute(outbound_query)
            outbound_messages = outbound_result.scalar()
            
            # Get AI messages
            ai_query = select(func.count(Message.id)).where(
                Message.sender == MessageSender.AI
            )
            ai_result = await self.db.execute(ai_query)
            ai_messages = ai_result.scalar()
            
            return MessageStatsResponse(
                total_messages=total_messages,
                inbound_messages=inbound_messages,
                outbound_messages=outbound_messages,
                ai_messages=ai_messages
            )
            
        except Exception as e:
            self.logger.error(f"Error getting global message stats: {str(e)}")
            raise ValidationError(f"Failed to get global message stats: {str(e)}")
    
    @staticmethod
    async def get_admin_stats(db: AsyncSession) -> Dict[str, Any]:
        """Get admin statistics for messages"""
        try:
            # Total messages
            total_query = select(func.count(Message.id))
            total_result = await db.execute(total_query)
            total_messages = total_result.scalar()
            
            # Messages today
            today = datetime.utcnow().date()
            today_query = select(func.count(Message.id)).where(
                func.date(Message.created_at) == today
            )
            today_result = await db.execute(today_query)
            messages_today = today_result.scalar()
            
            # Messages by type
            type_query = select(
                Message.message_type,
                func.count(Message.id)
            ).group_by(Message.message_type)
            type_result = await db.execute(type_query)
            messages_by_type = dict(type_result.fetchall())
            
            return {
                "total_messages": total_messages,
                "messages_today": messages_today,
                "messages_by_type": messages_by_type
            }
            
        except Exception as e:
            logger.error(f"Error getting admin message stats: {str(e)}")
            return {
                "total_messages": 0,
                "messages_today": 0,
                "messages_by_type": {}
            }