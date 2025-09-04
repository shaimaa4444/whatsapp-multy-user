#!/usr/bin/env python3
"""
Dependency Injection
Provides dependency injection for FastAPI endpoints
"""

import asyncio
from typing import Optional, AsyncGenerator, Annotated
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import jwt
from datetime import datetime

from app.core.config import get_settings
from app.core.database import get_db_session
from app.core.logging import get_logger
from app.models.user import User
from app.models.subscription import Subscription
from app.services.user import UserService
from app.services.subscription import SubscriptionService
from app.services.ai import AIService
from app.services.rag import RAGService
from app.services.file import FileService
from app.services.whatsapp import WhatsAppService
from app.services.conversation import ConversationService

settings = get_settings()
logger = get_logger(__name__)
security = HTTPBearer(auto_error=False)


# Database Dependencies
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get database session"""
    async with get_db_session() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            raise
        finally:
            await session.close()


# Authentication Dependencies
async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """Get current user from JWT token (optional)"""
    if not credentials:
        return None
    
    try:
        # Decode JWT token
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        
        user_id: int = payload.get("sub")
        if user_id is None:
            return None
        
        # Get user from database
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if user is None or not user.is_active:
            return None
        
        # Update last login
        user.last_login = datetime.utcnow()
        await db.commit()
        
        return user
        
    except jwt.PyJWTError:
        return None
    except Exception as e:
        logger.error(f"Error getting current user: {str(e)}")
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current user from JWT token (required)"""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    try:
        # Decode JWT token
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        
        user_id: int = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        # Get user from database
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is disabled",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        # Update last login
        user.last_login = datetime.utcnow()
        await db.commit()
        
        return user
        
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting current user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication error"
        )


async def get_current_admin_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current admin user"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


async def get_current_superuser(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current superuser"""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Superuser access required"
        )
    return current_user


# Subscription Dependencies
async def get_user_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Optional[Subscription]:
    """Get current user's active subscription"""
    try:
        stmt = select(Subscription).where(
            Subscription.user_id == current_user.id,
            Subscription.status == "active"
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()
        
    except Exception as e:
        logger.error(f"Error getting user subscription: {str(e)}")
        return None


async def require_active_subscription(
    subscription: Optional[Subscription] = Depends(get_user_subscription)
) -> Subscription:
    """Require active subscription"""
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Active subscription required"
        )
    
    # Check if subscription is expired
    if subscription.current_period_end < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Subscription expired"
        )
    
    return subscription


# Service Dependencies
async def get_user_service(
    db: AsyncSession = Depends(get_db)
) -> UserService:
    """Get user service"""
    return UserService(db)


async def get_subscription_service(
    db: AsyncSession = Depends(get_db)
) -> SubscriptionService:
    """Get subscription service"""
    return SubscriptionService(db)


async def get_ai_service(
    db: AsyncSession = Depends(get_db)
) -> AIService:
    """Get AI service"""
    return AIService(db)


async def get_rag_service(
    db: AsyncSession = Depends(get_db)
) -> RAGService:
    """Get RAG service"""
    return RAGService(db)


async def get_file_service(
    db: AsyncSession = Depends(get_db)
) -> FileService:
    """Get file service"""
    return FileService(db)


async def get_whatsapp_service(
    db: AsyncSession = Depends(get_db)
) -> WhatsAppService:
    """Get WhatsApp service"""
    return WhatsAppService(db)


async def get_conversation_service(
    db: AsyncSession = Depends(get_db)
) -> ConversationService:
    """Get conversation service"""
    return ConversationService(db)


# Rate Limiting Dependencies
class RateLimiter:
    """Simple rate limiter"""
    
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = {}
    
    async def check_rate_limit(self, key: str) -> bool:
        """Check if request is within rate limit"""
        now = datetime.utcnow().timestamp()
        
        # Clean old entries
        cutoff = now - self.window_seconds
        self.requests = {
            k: [t for t in times if t > cutoff]
            for k, times in self.requests.items()
        }
        
        # Check current key
        if key not in self.requests:
            self.requests[key] = []
        
        if len(self.requests[key]) >= self.max_requests:
            return False
        
        self.requests[key].append(now)
        return True


# Global rate limiters
api_rate_limiter = RateLimiter(max_requests=100, window_seconds=60)  # 100 requests per minute
ai_rate_limiter = RateLimiter(max_requests=20, window_seconds=60)    # 20 AI requests per minute
whatsapp_rate_limiter = RateLimiter(max_requests=50, window_seconds=60)  # 50 WhatsApp messages per minute


async def check_api_rate_limit(
    request: Request,
    current_user: User = Depends(get_current_user)
) -> None:
    """Check API rate limit"""
    client_ip = request.client.host
    key = f"api:{current_user.id}:{client_ip}"
    
    if not await api_rate_limiter.check_rate_limit(key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="API rate limit exceeded"
        )


async def check_ai_rate_limit(
    request: Request,
    current_user: User = Depends(get_current_user)
) -> None:
    """Check AI rate limit"""
    key = f"ai:{current_user.id}"
    
    if not await ai_rate_limiter.check_rate_limit(key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="AI rate limit exceeded"
        )


async def check_whatsapp_rate_limit(
    request: Request,
    current_user: User = Depends(get_current_user)
) -> None:
    """Check WhatsApp rate limit"""
    key = f"whatsapp:{current_user.id}"
    
    if not await whatsapp_rate_limiter.check_rate_limit(key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="WhatsApp rate limit exceeded"
        )


# Usage Limit Dependencies
async def check_ai_usage_limit(
    current_user: User = Depends(get_current_user),
    subscription: Optional[Subscription] = Depends(get_user_subscription),
    subscription_service: SubscriptionService = Depends(get_subscription_service)
) -> None:
    """Check AI usage limits"""
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Active subscription required for AI features"
        )
    
    # Check AI usage limits
    usage_stats = await subscription_service.get_current_usage(current_user.id)
    
    if usage_stats.ai_queries >= subscription.plan.ai_queries_limit:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="AI usage limit exceeded"
        )


async def check_message_usage_limit(
    current_user: User = Depends(get_current_user),
    subscription: Optional[Subscription] = Depends(get_user_subscription),
    subscription_service: SubscriptionService = Depends(get_subscription_service)
) -> None:
    """Check message usage limits"""
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Active subscription required"
        )
    
    # Check message usage limits
    usage_stats = await subscription_service.get_current_usage(current_user.id)
    
    if usage_stats.messages_sent >= subscription.plan.messages_limit:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Message usage limit exceeded"
        )


async def check_file_upload_limit(
    current_user: User = Depends(get_current_user),
    subscription: Optional[Subscription] = Depends(get_user_subscription),
    subscription_service: SubscriptionService = Depends(get_subscription_service)
) -> None:
    """Check file upload limits"""
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Active subscription required for file uploads"
        )
    
    # Check file storage limits
    usage_stats = await subscription_service.get_current_usage(current_user.id)
    
    if usage_stats.storage_used >= subscription.plan.storage_limit:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Storage limit exceeded"
        )


# Webhook Dependencies
async def verify_whatsapp_webhook(
    request: Request
) -> bool:
    """Verify WhatsApp webhook signature"""
    # This would implement webhook signature verification
    # For now, we'll just return True
    return True


async def verify_stripe_webhook(
    request: Request
) -> bool:
    """Verify Stripe webhook signature"""
    # This would implement Stripe webhook signature verification
    # For now, we'll just return True
    return True


# Dependency functions for backward compatibility
get_current_user_dep = get_current_user
get_current_active_user_dep = get_current_user
get_current_admin_user_dep = get_current_admin_user
get_current_superuser_dep = get_current_superuser
get_optional_user_dep = get_current_user_optional

# Type aliases for dependency injection
CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentUserOptional = Annotated[Optional[User], Depends(get_current_user_optional)]
CurrentAdminUser = Annotated[User, Depends(get_current_admin_user)]
CurrentSuperuser = Annotated[User, Depends(get_current_superuser)]
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]
UserSubscription = Annotated[Optional[Subscription], Depends(get_user_subscription)]
ActiveSubscription = Annotated[Subscription, Depends(require_active_subscription)]

# Service type aliases
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
SubscriptionServiceDep = Annotated[SubscriptionService, Depends(get_subscription_service)]
AIServiceDep = Annotated[AIService, Depends(get_ai_service)]
RAGServiceDep = Annotated[RAGService, Depends(get_rag_service)]
FileServiceDep = Annotated[FileService, Depends(get_file_service)]
WhatsAppServiceDep = Annotated[WhatsAppService, Depends(get_whatsapp_service)]
ConversationServiceDep = Annotated[ConversationService, Depends(get_conversation_service)]