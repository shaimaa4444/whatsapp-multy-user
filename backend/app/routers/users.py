from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
from pathlib import Path

from app.database import get_db
from app.models.user import User, UserProfile
from app.schemas.user import (
    UserProfileUpdate, UserProfileResponse, UserListResponse,
    UserStatsResponse, UserPreferencesUpdate
)
from app.core.security import (
    get_current_user, get_current_verified_user, get_current_superuser
)
from app.core.email import send_welcome_email
from app.config import get_settings

settings = get_settings()
router = APIRouter()

@router.get("/profile", response_model=UserProfileResponse)
async def get_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user profile"""
    
    # Ensure profile exists
    if not current_user.profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(current_user)
    
    return UserProfileResponse.from_orm(current_user)

@router.put("/profile", response_model=UserProfileResponse)
async def update_user_profile(
    profile_data: UserProfileUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Update user profile"""
    
    # Get or create profile
    profile = current_user.profile
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
        db.flush()
    
    # Update profile fields
    update_data = profile_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        if hasattr(profile, field):
            setattr(profile, field, value)
    
    profile.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(current_user)
    
    return UserProfileResponse.from_orm(current_user)

@router.post("/upload-avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Upload user avatar"""
    
    # Validate file type
    allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only image files are allowed (JPEG, PNG, GIF, WebP)"
        )
    
    # Validate file size (max 5MB)
    max_size = 5 * 1024 * 1024  # 5MB
    file_content = await file.read()
    if len(file_content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size must be less than 5MB"
        )
    
    # Create uploads directory
    upload_dir = Path(settings.upload_dir) / "avatars"
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename
    file_extension = Path(file.filename).suffix
    filename = f"user_{current_user.id}_{int(datetime.utcnow().timestamp())}{file_extension}"
    file_path = upload_dir / filename
    
    # Save file
    with open(file_path, "wb") as buffer:
        buffer.write(file_content)
    
    # Update user profile
    profile = current_user.profile
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
        db.flush()
    
    # Remove old avatar if exists
    if profile.avatar_url:
        old_file_path = Path(settings.upload_dir) / profile.avatar_url.replace('/uploads/', '')
        if old_file_path.exists():
            old_file_path.unlink()
    
    # Update avatar URL
    profile.avatar_url = f"/uploads/avatars/{filename}"
    profile.updated_at = datetime.utcnow()
    db.commit()
    
    return {
        "message": "Avatar uploaded successfully",
        "avatar_url": profile.avatar_url
    }

@router.delete("/avatar")
async def delete_avatar(
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Delete user avatar"""
    
    profile = current_user.profile
    if not profile or not profile.avatar_url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No avatar found"
        )
    
    # Remove file
    file_path = Path(settings.upload_dir) / profile.avatar_url.replace('/uploads/', '')
    if file_path.exists():
        file_path.unlink()
    
    # Update profile
    profile.avatar_url = None
    profile.updated_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Avatar deleted successfully"}

@router.get("/preferences")
async def get_user_preferences(
    current_user: User = Depends(get_current_user)
):
    """Get user preferences"""
    
    profile = current_user.profile
    if not profile:
        return {
            "language": "ar",
            "timezone": "Asia/Damascus",
            "notifications_enabled": True,
            "email_notifications": True,
            "whatsapp_notifications": True,
            "ai_suggestions": True,
            "auto_reply": False,
            "theme": "light"
        }
    
    return {
        "language": profile.language,
        "timezone": profile.timezone,
        "notifications_enabled": profile.notifications_enabled,
        "email_notifications": profile.email_notifications,
        "whatsapp_notifications": profile.whatsapp_notifications,
        "ai_suggestions": profile.ai_suggestions,
        "auto_reply": profile.auto_reply,
        "theme": profile.theme
    }

@router.put("/preferences")
async def update_user_preferences(
    preferences: UserPreferencesUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Update user preferences"""
    
    # Get or create profile
    profile = current_user.profile
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
        db.flush()
    
    # Update preferences
    update_data = preferences.dict(exclude_unset=True)
    for field, value in update_data.items():
        if hasattr(profile, field):
            setattr(profile, field, value)
    
    profile.updated_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Preferences updated successfully"}

@router.get("/stats", response_model=UserStatsResponse)
async def get_user_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user statistics"""
    
    from app.models.conversation import Conversation
    from app.models.message import Message
    from app.models.file_upload import FileUpload
    
    # Get conversation stats
    total_conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).count()
    
    active_conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id,
        Conversation.status == 'active'
    ).count()
    
    # Get message stats
    total_messages = db.query(Message).join(Conversation).filter(
        Conversation.user_id == current_user.id
    ).count()
    
    # Get file upload stats
    total_files = db.query(FileUpload).filter(
        FileUpload.user_id == current_user.id
    ).count()
    
    total_storage = db.query(FileUpload).filter(
        FileUpload.user_id == current_user.id
    ).with_entities(db.func.sum(FileUpload.file_size)).scalar() or 0
    
    # Get subscription info
    subscription_status = None
    subscription_plan = None
    if hasattr(current_user, 'subscription') and current_user.subscription:
        subscription_status = current_user.subscription.status.value
        subscription_plan = current_user.subscription.plan.name if current_user.subscription.plan else None
    
    return UserStatsResponse(
        total_conversations=total_conversations,
        active_conversations=active_conversations,
        total_messages=total_messages,
        total_files=total_files,
        total_storage_bytes=total_storage,
        subscription_status=subscription_status,
        subscription_plan=subscription_plan,
        member_since=current_user.created_at
    )

@router.get("/activity")
async def get_user_activity(
    limit: int = 10,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user recent activity"""
    
    from app.models.conversation import Conversation
    from app.models.message import Message
    
    # Get recent conversations
    recent_conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Conversation.updated_at.desc()).limit(5).all()
    
    # Get recent messages
    recent_messages = db.query(Message).join(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Message.created_at.desc()).limit(5).all()
    
    activity = []
    
    # Add conversation activities
    for conv in recent_conversations:
        activity.append({
            "type": "conversation",
            "action": "updated",
            "timestamp": conv.updated_at,
            "data": {
                "id": conv.id,
                "title": conv.title,
                "status": conv.status.value if conv.status else None
            }
        })
    
    # Add message activities
    for msg in recent_messages:
        activity.append({
            "type": "message",
            "action": "sent" if msg.direction.value == "outbound" else "received",
            "timestamp": msg.created_at,
            "data": {
                "id": msg.id,
                "conversation_id": msg.conversation_id,
                "message_type": msg.message_type.value if msg.message_type else None
            }
        })
    
    # Sort by timestamp
    activity.sort(key=lambda x: x["timestamp"], reverse=True)
    
    return {
        "activity": activity[offset:offset + limit],
        "total": len(activity)
    }

# Admin endpoints
@router.get("/admin/users", response_model=List[UserListResponse])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    is_verified: Optional[bool] = None,
    current_user: User = Depends(get_current_superuser),
    db: Session = Depends(get_db)
):
    """List all users (admin only)"""
    
    query = db.query(User)
    
    # Apply filters
    if search:
        query = query.filter(
            (User.email.contains(search)) |
            (User.username.contains(search))
        )
    
    if is_active is not None:
        query = query.filter(User.is_active == is_active)
    
    if is_verified is not None:
        query = query.filter(User.is_verified == is_verified)
    
    users = query.offset(skip).limit(limit).all()
    
    return [UserListResponse.from_orm(user) for user in users]

@router.get("/admin/users/{user_id}", response_model=UserProfileResponse)
async def get_user_by_id(
    user_id: int,
    current_user: User = Depends(get_current_superuser),
    db: Session = Depends(get_db)
):
    """Get user by ID (admin only)"""
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserProfileResponse.from_orm(user)

@router.put("/admin/users/{user_id}/status")
async def update_user_status(
    user_id: int,
    is_active: bool,
    current_user: User = Depends(get_current_superuser),
    db: Session = Depends(get_db)
):
    """Update user status (admin only)"""
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    user.is_active = is_active
    user.updated_at = datetime.utcnow()
    db.commit()
    
    return {
        "message": f"User {'activated' if is_active else 'deactivated'} successfully"
    }

@router.post("/admin/users/{user_id}/send-welcome")
async def send_welcome_email_admin(
    user_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_superuser),
    db: Session = Depends(get_db)
):
    """Send welcome email to user (admin only)"""
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    user_name = user.profile.first_name if user.profile and user.profile.first_name else user.username
    
    background_tasks.add_task(
        send_welcome_email,
        user.email,
        user_name
    )
    
    return {"message": "Welcome email sent successfully"}

@router.delete("/admin/users/{user_id}")
async def delete_user_admin(
    user_id: int,
    current_user: User = Depends(get_current_superuser),
    db: Session = Depends(get_db)
):
    """Delete user (admin only)"""
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )
    
    # Soft delete - deactivate account
    user.is_active = False
    user.updated_at = datetime.utcnow()
    db.commit()
    
    return {"message": "User deleted successfully"}