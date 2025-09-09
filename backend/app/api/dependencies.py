#!/usr/bin/env python3
"""
API Dependencies and common utilities
"""

from typing import Optional, Dict, Any, List
from uuid import UUID
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, status, Request, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import jwt
from pydantic import BaseModel, Field

from app.core import (
    get_db,
    settings,
    get_logger,
    get_cache_manager
)
from app.models import User, Subscription, Conversation
from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ValidationError,
    UsageLimitExceededError
)
from app.core.security import verify_token
from app.services import UserService, SubscriptionService

# Security scheme
security = HTTPBearer(auto_error=False)


class PaginationParams(BaseModel):
    """Pagination parameters"""
    page: int = Field(default=1, ge=1, description="Page number")
    size: int = Field(default=20, ge=1, le=100, description="Page size")
    
    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size
    
    @property
    def limit(self) -> int:
        return self.size


class FilterParams(BaseModel):
    """Common filter parameters"""
    search: Optional[str] = Field(default=None, description="Search query")
    sort_by: Optional[str] = Field(default="created_at", description="Sort field")
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$", description="Sort order")
    date_from: Optional[datetime] = Field(default=None, description="Filter from date")
    date_to: Optional[datetime] = Field(default=None, description="Filter to date")


class RateLimitInfo(BaseModel):
    """Rate limit information"""
    limit: int
    remaining: int
    reset_time: datetime
    retry_after: Optional[int] = None


# Dependency functions

def get_pagination_params(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size")
) -> PaginationParams:
    """Get pagination parameters"""
    return PaginationParams(page=page, size=size)


def get_filter_params(
    search: Optional[str] = Query(None, description="Search query"),
    sort_by: Optional[str] = Query("created_at", description="Sort field"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order"),
    date_from: Optional[datetime] = Query(None, description="Filter from date"),
    date_to: Optional[datetime] = Query(None, description="Filter to date")
) -> FilterParams:
    """Get filter parameters"""
    return FilterParams(
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        date_from=date_from,
        date_to=date_to
    )


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current authenticated user"""
    if not credentials:
        raise AuthenticationError("Authentication required")
    
    try:
        # Verify token
        payload = verify_token(credentials.credentials)
        user_id = payload.get("sub")
        
        if not user_id:
            raise AuthenticationError("Invalid token")
        
        # Check cache first
        cache_key = f"user:{user_id}"
        cached_user = await get_cache_manager().get(cache_key)
        
        if cached_user:
            return User(**cached_user)
        
        # Get user from database
        user = await UserService.get_by_id(db, UUID(user_id))
        if not user:
            raise AuthenticationError("User not found")
        
        if not user.is_active:
            raise AuthenticationError("User account is disabled")
        
        # Cache user for 5 minutes
        await get_cache_manager().set(
            cache_key,
            user.dict(),
            expire=300
        )
        
        return user
        
    except jwt.ExpiredSignatureError:
        raise AuthenticationError("Token has expired")
    except jwt.InvalidTokenError:
        raise AuthenticationError("Invalid token")
    except Exception as e:
        get_logger().error(f"Authentication error: {str(e)}")
        raise AuthenticationError("Authentication failed")


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user"""
    if not current_user.is_active:
        raise AuthenticationError("User account is disabled")
    
    if not current_user.email_verified:
        raise AuthenticationError("Email verification required")
    
    return current_user


async def get_current_superuser(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current superuser"""
    if not current_user.is_superuser:
        raise AuthorizationError("Superuser access required")
    
    return current_user


async def get_user_subscription(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Optional[Subscription]:
    """Get current user's active subscription"""
    try:
        # Check cache first
        cache_key = f"user_subscription:{current_user.id}"
        cached_subscription = await get_cache_manager().get(cache_key)
        
        if cached_subscription:
            return Subscription(**cached_subscription) if cached_subscription else None
        
        # Get subscription from database
        subscription = await SubscriptionService.get_active_subscription(
            db, current_user.id
        )
        
        # Cache subscription for 10 minutes
        await get_cache_manager().set(
            cache_key,
            subscription.dict() if subscription else None,
            expire=600
        )
        
        return subscription
        
    except Exception as e:
        get_logger().error(f"Get user subscription error: {str(e)}")
        return None


async def check_subscription_access(
    feature: str,
    current_user: User = Depends(get_current_active_user),
    subscription: Optional[Subscription] = Depends(get_user_subscription)
) -> bool:
    """Check if user has access to a specific feature"""
    try:
        # Free tier users have limited access
        if not subscription:
            free_features = [
                "basic_chat",
                "limited_messages",
                "basic_ai"
            ]
            return feature in free_features
        
        # Check subscription plan features
        plan_features = {
            "starter": [
                "basic_chat",
                "unlimited_messages",
                "basic_ai",
                "whatsapp_integration"
            ],
            "professional": [
                "basic_chat",
                "unlimited_messages",
                "advanced_ai",
                "whatsapp_integration",
                "custom_prompts",
                "analytics"
            ],
            "enterprise": [
                "basic_chat",
                "unlimited_messages",
                "advanced_ai",
                "whatsapp_integration",
                "custom_prompts",
                "analytics",
                "priority_support",
                "custom_integrations",
                "white_label"
            ]
        }
        
        allowed_features = plan_features.get(subscription.plan_type, [])
        return feature in allowed_features
        
    except Exception as e:
        get_logger().error(f"Check subscription access error: {str(e)}")
        return False


async def require_subscription_access(
    feature: str,
    current_user: User = Depends(get_current_active_user),
    subscription: Optional[Subscription] = Depends(get_user_subscription)
) -> None:
    """Require subscription access to a feature"""
    has_access = await check_subscription_access(feature, current_user, subscription)
    
    if not has_access:
        raise AuthorizationError(
            f"Subscription upgrade required for {feature}",
            details={
                "feature": feature,
                "current_plan": subscription.plan_type if subscription else "free",
                "upgrade_url": "/billing/upgrade"
            }
        )


async def get_conversation_access(
    conversation_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Conversation:
    """Check if user has access to a conversation"""
    try:
        # Get conversation
        stmt = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
            Conversation.deleted_at.is_(None)
        )
        result = await db.execute(stmt)
        conversation = result.scalar_one_or_none()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        return conversation
        
    except HTTPException:
        raise
    except Exception as e:
        get_logger().error(f"Get conversation access error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to check conversation access"
        )


async def check_rate_limit(
    request: Request,
    current_user: Optional[User] = None,
    limit_type: str = "general",
    max_requests: int = 100,
    window_seconds: int = 3600
) -> RateLimitInfo:
    """Check rate limiting"""
    try:
        # Determine rate limit key
        if current_user:
            rate_key = f"rate_limit:{limit_type}:user:{current_user.id}"
        else:
            client_ip = request.client.host
            rate_key = f"rate_limit:{limit_type}:ip:{client_ip}"
        
        # Get current count
        current_count = await get_cache_manager().get(rate_key) or 0
        current_count = int(current_count)
        
        # Calculate reset time
        reset_time = datetime.utcnow() + timedelta(seconds=window_seconds)
        
        # Check if limit exceeded
        if current_count >= max_requests:
            retry_after = window_seconds
            raise UsageLimitExceededError(
                f"Rate limit exceeded for {limit_type}",
                details={
                    "limit": max_requests,
                    "remaining": 0,
                    "reset_time": reset_time.isoformat(),
                    "retry_after": retry_after
                }
            )
        
        # Increment counter
        await get_cache_manager().set(
            rate_key,
            current_count + 1,
            expire=window_seconds
        )
        
        return RateLimitInfo(
            limit=max_requests,
            remaining=max_requests - current_count - 1,
            reset_time=reset_time
        )
        
    except UsageLimitExceededError:
        raise
    except Exception as e:
        get_logger().error(f"Rate limit check error: {str(e)}")
        # Allow request if rate limiting fails
        return RateLimitInfo(
            limit=max_requests,
            remaining=max_requests - 1,
            reset_time=datetime.utcnow() + timedelta(seconds=window_seconds)
        )


async def require_rate_limit(
    request: Request,
    current_user: Optional[User] = None,
    limit_type: str = "general",
    max_requests: int = 100,
    window_seconds: int = 3600
) -> None:
    """Require rate limit check"""
    await check_rate_limit(
        request,
        current_user,
        limit_type,
        max_requests,
        window_seconds
    )


def validate_uuid(uuid_string: str) -> UUID:
    """Validate and convert UUID string"""
    try:
        return UUID(uuid_string)
    except ValueError:
        raise ValidationError(f"Invalid UUID format: {uuid_string}")


def validate_pagination(page: int, size: int) -> None:
    """Validate pagination parameters"""
    if page < 1:
        raise ValidationError("Page must be >= 1")
    
    if size < 1 or size > 100:
        raise ValidationError("Size must be between 1 and 100")


def validate_date_range(date_from: Optional[datetime], date_to: Optional[datetime]) -> None:
    """Validate date range"""
    if date_from and date_to and date_from > date_to:
        raise ValidationError("date_from must be before date_to")
    
    if date_from and date_from > datetime.utcnow():
        raise ValidationError("date_from cannot be in the future")


async def log_api_access(
    request: Request,
    current_user: Optional[User] = None,
    action: str = "api_access"
) -> None:
    """Log API access for audit purposes"""
    try:
        log_data = {
            "action": action,
            "method": request.method,
            "url": str(request.url),
            "user_agent": request.headers.get("user-agent"),
            "ip_address": request.client.host,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if current_user:
            log_data["user_id"] = str(current_user.id)
            log_data["user_email"] = current_user.email
        
        # Log to audit system
        get_logger().info(f"API Access: {action}", extra=log_data)
        
    except Exception as e:
        get_logger().error(f"Log API access error: {str(e)}")


# Common dependency combinations

def get_authenticated_user_with_rate_limit(
    limit_type: str = "general",
    max_requests: int = 100,
    window_seconds: int = 3600
):
    """Get authenticated user with rate limiting"""
    async def dependency(
        request: Request,
        current_user: User = Depends(get_current_active_user)
    ) -> User:
        await require_rate_limit(
            request,
            current_user,
            limit_type,
            max_requests,
            window_seconds
        )
        return current_user
    
    return dependency


def get_user_with_subscription_access(feature: str):
    """Get user with subscription access check"""
    async def dependency(
        current_user: User = Depends(get_current_active_user),
        subscription: Optional[Subscription] = Depends(get_user_subscription)
    ) -> User:
        await require_subscription_access(feature, current_user, subscription)
        return current_user
    
    return dependency


def get_conversation_with_access():
    """Get conversation with access check"""
    async def dependency(
        conversation_id: UUID,
        current_user: User = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db)
    ) -> Conversation:
        return await get_conversation_access(conversation_id, current_user, db)
    
    return dependency