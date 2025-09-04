#!/usr/bin/env python3
"""
User management endpoints
"""

from typing import List, Optional, Dict, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import (
    get_db,
    get_current_active_user,
    get_current_superuser,
    require_scopes,
    get_logger,
    get_cache_manager,
    publish_event,
    EventType
)
from app.models import User
from app.schemas import (
    UserResponse,
    UserUpdate,
    UserCreate,
    UserList,
    ProfileUpdate,
    NotificationSettings,
    UserStats
)
from app.services import UserService, FileService
from app.core.exceptions import (
    UserNotFoundError,
    ValidationError,
    InsufficientPermissionsError
)

logger = get_logger(__name__)
cache_manager = get_cache_manager()
router = APIRouter()


@router.get("/", response_model=UserList)
async def get_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    is_verified: Optional[bool] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get all users (Admin only)
    """
    try:
        users, total = await UserService.get_users(
            db,
            skip=skip,
            limit=limit,
            search=search,
            is_active=is_active,
            is_verified=is_verified
        )
        
        return {
            "users": users,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Get users error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users"
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Get current user profile
    """
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_current_user_profile(
    profile_data: ProfileUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Update current user profile
    """
    try:
        updated_user = await UserService.update_profile(
            db,
            current_user.id,
            profile_data.dict(exclude_unset=True)
        )
        
        # Publish profile update event
        await publish_event(
            EventType.USER_PROFILE_UPDATED,
            {
                "user_id": current_user.id,
                "email": current_user.email,
                "updated_fields": list(profile_data.dict(exclude_unset=True).keys())
            },
            user_id=current_user.id
        )
        
        logger.info(f"Profile updated: {current_user.email}")
        
        return updated_user
        
    except Exception as e:
        logger.error(f"Profile update error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/me/avatar", response_model=Dict[str, str])
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Upload user avatar
    """
    try:
        # Validate file type
        if not file.content_type.startswith('image/'):
            raise ValidationError("File must be an image")
        
        # Upload file
        file_info = await FileService.upload_avatar(
            file,
            user_id=current_user.id
        )
        
        # Update user avatar URL
        await UserService.update_avatar(db, current_user.id, file_info['url'])
        
        # Publish avatar update event
        await publish_event(
            EventType.USER_AVATAR_UPDATED,
            {
                "user_id": current_user.id,
                "email": current_user.email,
                "avatar_url": file_info['url']
            },
            user_id=current_user.id
        )
        
        logger.info(f"Avatar updated: {current_user.email}")
        
        return {
            "message": "Avatar uploaded successfully",
            "avatar_url": file_info['url']
        }
        
    except Exception as e:
        logger.error(f"Avatar upload error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/me/avatar")
async def delete_avatar(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete user avatar
    """
    try:
        # Delete avatar file if exists
        if current_user.avatar_url:
            await FileService.delete_file(current_user.avatar_url)
        
        # Update user avatar URL to None
        await UserService.update_avatar(db, current_user.id, None)
        
        logger.info(f"Avatar deleted: {current_user.email}")
        
        return {"message": "Avatar deleted successfully"}
        
    except Exception as e:
        logger.error(f"Avatar deletion error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/me/stats", response_model=UserStats)
async def get_user_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get current user statistics
    """
    try:
        stats = await UserService.get_user_stats(db, current_user.id)
        return stats
        
    except Exception as e:
        logger.error(f"Get user stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user statistics"
        )


@router.get("/me/notifications", response_model=NotificationSettings)
async def get_notification_settings(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user notification settings
    """
    try:
        settings = await UserService.get_notification_settings(db, current_user.id)
        return settings
        
    except Exception as e:
        logger.error(f"Get notification settings error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notification settings"
        )


@router.put("/me/notifications", response_model=NotificationSettings)
async def update_notification_settings(
    settings_data: NotificationSettings,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Update user notification settings
    """
    try:
        updated_settings = await UserService.update_notification_settings(
            db,
            current_user.id,
            settings_data.dict()
        )
        
        logger.info(f"Notification settings updated: {current_user.email}")
        
        return updated_settings
        
    except Exception as e:
        logger.error(f"Update notification settings error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/me")
async def delete_current_user_account(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete current user account
    """
    try:
        # Soft delete user account
        await UserService.soft_delete(db, current_user.id)
        
        # Publish account deletion event
        await publish_event(
            EventType.USER_ACCOUNT_DELETED,
            {
                "user_id": current_user.id,
                "email": current_user.email
            },
            user_id=current_user.id
        )
        
        logger.info(f"Account deleted: {current_user.email}")
        
        return {"message": "Account deleted successfully"}
        
    except Exception as e:
        logger.error(f"Account deletion error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete account"
        )


# Admin endpoints
@router.get("/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: UUID,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get user by ID (Admin only)
    """
    try:
        user = await UserService.get_by_id(db, user_id)
        if not user:
            raise UserNotFoundError("User not found")
        
        return user
        
    except Exception as e:
        logger.error(f"Get user by ID error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Update user (Admin only)
    """
    try:
        user = await UserService.get_by_id(db, user_id)
        if not user:
            raise UserNotFoundError("User not found")
        
        updated_user = await UserService.update(
            db,
            user_id,
            user_data.dict(exclude_unset=True)
        )
        
        # Publish user update event
        await publish_event(
            EventType.USER_UPDATED,
            {
                "user_id": user_id,
                "updated_by": current_user.id,
                "updated_fields": list(user_data.dict(exclude_unset=True).keys())
            },
            user_id=user_id
        )
        
        logger.info(f"User updated by admin: {user.email}")
        
        return updated_user
        
    except Exception as e:
        logger.error(f"Update user error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{user_id}/activate")
async def activate_user(
    user_id: UUID,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Activate user account (Admin only)
    """
    try:
        user = await UserService.get_by_id(db, user_id)
        if not user:
            raise UserNotFoundError("User not found")
        
        await UserService.delete(db, user_id)
        
        # Publish user activation event
        await publish_event(
            EventType.USER_ACTIVATED,
            {
                "user_id": user_id,
                "activated_by": current_user.id,
                "email": user.email
            },
            user_id=user_id
        )
        
        logger.info(f"User activated by admin: {user.email}")
        
        return {"message": "User activated successfully"}
        
    except Exception as e:
        logger.error(f"Activate user error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{user_id}/deactivate")
async def deactivate_user(
    user_id: UUID,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Deactivate user account (Admin only)
    """
    try:
        user = await UserService.get_by_id(db, user_id)
        if not user:
            raise UserNotFoundError("User not found")
        
        if user.id == current_user.id:
            raise ValidationError("Cannot deactivate your own account")
        
        await UserService.deactivate(db, user_id)
        
        # Publish user deactivation event
        await publish_event(
            EventType.USER_DEACTIVATED,
            {
                "user_id": user_id,
                "deactivated_by": current_user.id,
                "email": user.email
            },
            user_id=user_id
        )
        
        logger.info(f"User deactivated by admin: {user.email}")
        
        return {"message": "User deactivated successfully"}
        
    except Exception as e:
        logger.error(f"Deactivate user error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{user_id}")
async def delete_user(
    user_id: UUID,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete user account (Admin only)
    """
    try:
        user = await UserService.get_by_id(db, user_id)
        if not user:
            raise UserNotFoundError("User not found")
        
        if user.id == current_user.id:
            raise ValidationError("Cannot delete your own account")
        
        await UserService.delete(db, user_id)
        
        # Publish user deletion event
        await publish_event(
            EventType.USER_DELETED,
            {
                "user_id": user_id,
                "deleted_by": current_user.id,
                "email": user.email
            },
            user_id=user_id
        )
        
        logger.info(f"User deleted by admin: {user.email}")
        
        return {"message": "User deleted successfully"}
        
    except Exception as e:
        logger.error(f"Delete user error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete user"
        )