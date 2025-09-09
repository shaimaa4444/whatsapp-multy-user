#!/usr/bin/env python3
"""
Admin Service
Handles admin operations, audit logging, and system management
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from uuid import UUID, uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import and_, or_, func, desc, select, update, delete
from sqlalchemy.orm import selectinload
import jwt
from passlib.context import CryptContext

from ..core.config import settings
from ..core.logging import get_logger
from ..models.user import User
from ..models.conversation import Conversation
from ..models.message import Message
from ..models.subscription import Subscription
from ..core.exceptions import (
    RecordNotFoundError,
    ValidationError,
    AuthorizationError
)

logger = get_logger(__name__)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AdminService:
    """Service for admin operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.logger = logger
    
    @staticmethod
    async def log_action(
        db: AsyncSession,
        admin_id: UUID,
        action: str,
        target_type: str,
        target_id: Optional[UUID] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Log admin action for audit trail"""
        try:
            # In a real implementation, this would save to an audit log table
            # For now, we'll just log it
            logger.info(
                f"Admin action logged",
                extra={
                    "admin_id": str(admin_id),
                    "action": action,
                    "target_type": target_type,
                    "target_id": str(target_id) if target_id else None,
                    "details": details,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            return True
            
        except Exception as e:
            logger.error(f"Error logging admin action: {str(e)}")
            return False
    
    async def create_impersonation_token(
        self,
        admin_id: UUID,
        target_user_id: UUID,
        duration_hours: int = 1
    ) -> str:
        """Create impersonation token for admin to act as user"""
        try:
            # Verify target user exists
            user_query = select(User).where(User.id == target_user_id)
            user_result = await self.db.execute(user_query)
            user = user_result.scalar_one_or_none()
            
            if not user:
                raise RecordNotFoundError(f"User {target_user_id} not found")
            
            # Create impersonation token
            payload = {
                "sub": str(target_user_id),
                "admin_id": str(admin_id),
                "impersonation": True,
                "exp": datetime.utcnow() + timedelta(hours=duration_hours),
                "iat": datetime.utcnow()
            }
            
            token = jwt.encode(
                payload,
                settings.SECRET_KEY,
                algorithm="HS256"
            )
            
            self.logger.info(
                f"Impersonation token created for user {target_user_id} by admin {admin_id}"
            )
            
            return token
            
        except RecordNotFoundError:
            raise
        except Exception as e:
            self.logger.error(f"Error creating impersonation token: {str(e)}")
            raise ValidationError(f"Failed to create impersonation token: {str(e)}")
    
    async def get_analytics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        granularity: str = "day"
    ) -> Dict[str, Any]:
        """Get system analytics"""
        try:
            if not start_date:
                start_date = datetime.utcnow() - timedelta(days=30)
            if not end_date:
                end_date = datetime.utcnow()
            
            # User analytics
            user_query = select(func.count(User.id)).where(
                and_(
                    User.created_at >= start_date,
                    User.created_at <= end_date
                )
            )
            user_result = await self.db.execute(user_query)
            new_users = user_result.scalar()
            
            # Active users
            active_user_query = select(func.count(func.distinct(Conversation.user_id))).where(
                and_(
                    Conversation.updated_at >= start_date,
                    Conversation.updated_at <= end_date
                )
            )
            active_user_result = await self.db.execute(active_user_query)
            active_users = active_user_result.scalar()
            
            # Message analytics
            message_query = select(func.count(Message.id)).where(
                and_(
                    Message.created_at >= start_date,
                    Message.created_at <= end_date
                )
            )
            message_result = await self.db.execute(message_query)
            total_messages = message_result.scalar()
            
            # Conversation analytics
            conversation_query = select(func.count(Conversation.id)).where(
                and_(
                    Conversation.created_at >= start_date,
                    Conversation.created_at <= end_date
                )
            )
            conversation_result = await self.db.execute(conversation_query)
            new_conversations = conversation_result.scalar()
            
            return {
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                    "granularity": granularity
                },
                "users": {
                    "new_users": new_users,
                    "active_users": active_users
                },
                "messages": {
                    "total_messages": total_messages
                },
                "conversations": {
                    "new_conversations": new_conversations
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error getting analytics: {str(e)}")
            raise ValidationError(f"Failed to get analytics: {str(e)}")
    
    async def get_usage_stats(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get system usage statistics"""
        try:
            if not start_date:
                start_date = datetime.utcnow() - timedelta(days=7)
            if not end_date:
                end_date = datetime.utcnow()
            
            # API usage stats (placeholder)
            api_calls = 0  # Would be tracked in a real implementation
            
            # Storage usage
            total_messages = await self.db.execute(
                select(func.count(Message.id))
            )
            message_count = total_messages.scalar()
            
            # Active sessions (placeholder)
            active_sessions = 0  # Would be tracked in Redis or similar
            
            return {
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat()
                },
                "api": {
                    "total_calls": api_calls,
                    "calls_per_day": api_calls / max(1, (end_date - start_date).days)
                },
                "storage": {
                    "total_messages": message_count,
                    "estimated_size_mb": message_count * 0.5  # Rough estimate
                },
                "sessions": {
                    "active_sessions": active_sessions
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error getting usage stats: {str(e)}")
            raise ValidationError(f"Failed to get usage stats: {str(e)}")
    
    async def get_audit_logs(
        self,
        page: int = 1,
        size: int = 20,
        admin_id: Optional[UUID] = None,
        action: Optional[str] = None,
        target_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Get audit logs with filtering"""
        try:
            # In a real implementation, this would query an audit log table
            # For now, return empty results
            logs = []
            total = 0
            
            self.logger.info(
                f"Audit logs requested: page={page}, size={size}, admin_id={admin_id}"
            )
            
            return logs, total
            
        except Exception as e:
            self.logger.error(f"Error getting audit logs: {str(e)}")
            raise ValidationError(f"Failed to get audit logs: {str(e)}")
    
    async def cleanup_system(self) -> Dict[str, Any]:
        """Perform system cleanup operations"""
        try:
            cleanup_results = {
                "deleted_messages": 0,
                "deleted_conversations": 0,
                "cleaned_files": 0,
                "freed_space_mb": 0
            }
            
            # Clean up old deleted messages (older than 30 days)
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            # Delete old soft-deleted messages
            deleted_messages_query = delete(Message).where(
                and_(
                    Message.status == "deleted",
                    Message.updated_at < cutoff_date
                )
            )
            
            deleted_result = await self.db.execute(deleted_messages_query)
            cleanup_results["deleted_messages"] = deleted_result.rowcount
            
            # Clean up orphaned conversations
            orphaned_conversations_query = delete(Conversation).where(
                ~Conversation.id.in_(
                    select(Message.conversation_id).distinct()
                )
            )
            
            orphaned_result = await self.db.execute(orphaned_conversations_query)
            cleanup_results["deleted_conversations"] = orphaned_result.rowcount
            
            await self.db.commit()
            
            self.logger.info(f"System cleanup completed: {cleanup_results}")
            
            return cleanup_results
            
        except Exception as e:
            await self.db.rollback()
            self.logger.error(f"Error during system cleanup: {str(e)}")
            raise ValidationError(f"Failed to cleanup system: {str(e)}")
    
    async def get_system_health(self) -> Dict[str, Any]:
        """Get system health status"""
        try:
            # Database health
            db_health = True
            try:
                await self.db.execute(select(1))
            except Exception:
                db_health = False
            
            # Get basic stats
            user_count_query = select(func.count(User.id))
            user_result = await self.db.execute(user_count_query)
            total_users = user_result.scalar()
            
            message_count_query = select(func.count(Message.id))
            message_result = await self.db.execute(message_count_query)
            total_messages = message_result.scalar()
            
            # Active users (last 24 hours)
            yesterday = datetime.utcnow() - timedelta(days=1)
            active_users_query = select(func.count(func.distinct(Conversation.user_id))).where(
                Conversation.updated_at >= yesterday
            )
            active_result = await self.db.execute(active_users_query)
            active_users = active_result.scalar()
            
            return {
                "status": "healthy" if db_health else "unhealthy",
                "database": {
                    "connected": db_health,
                    "total_users": total_users,
                    "total_messages": total_messages,
                    "active_users_24h": active_users
                },
                "services": {
                    "api": "healthy",
                    "whatsapp": "unknown",  # Would check external service
                    "ai": "unknown"  # Would check AI service
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error getting system health: {str(e)}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }