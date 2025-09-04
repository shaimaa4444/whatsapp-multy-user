from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

from app.models.user import User, UserProfile
from app.schemas.user import (
    UserUpdate, 
    UserResponse, 
    UserWithProfile,
    UserProfileUpdate,
    UserList,
    UserStats
)
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)

class UserService:
    """User management service"""
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
        """Get user by ID"""
        return db.query(User).filter(
            and_(
                User.id == user_id,
                User.is_deleted == False
            )
        ).first()
    
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> Optional[User]:
        """Get user by email"""
        return db.query(User).filter(
            and_(
                User.email == email,
                User.is_deleted == False
            )
        ).first()
    
    @staticmethod
    def get_user_by_phone(db: Session, phone_number: str) -> Optional[User]:
        """Get user by phone number"""
        return db.query(User).filter(
            and_(
                User.phone_number == phone_number,
                User.is_deleted == False
            )
        ).first()
    
    @staticmethod
    def update_user(
        db: Session, 
        user: User, 
        user_update: UserUpdate
    ) -> Dict[str, Any]:
        """Update user information"""
        try:
            update_data = user_update.dict(exclude_unset=True)
            
            # Check if phone number is being updated and if it's already taken
            if "phone_number" in update_data:
                existing_phone = db.query(User).filter(
                    and_(
                        User.phone_number == update_data["phone_number"],
                        User.id != user.id,
                        User.is_deleted == False
                    )
                ).first()
                
                if existing_phone:
                    return {
                        "success": False,
                        "message": "Phone number already exists",
                        "error_code": "PHONE_EXISTS"
                    }
            
            # Update user fields
            for field, value in update_data.items():
                if hasattr(user, field):
                    setattr(user, field, value)
            
            user.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(user)
            
            return {
                "success": True,
                "message": "User updated successfully",
                "user": UserResponse.from_orm(user)
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating user {user.id}: {str(e)}")
            return {
                "success": False,
                "message": "User update failed",
                "error": str(e)
            }
    
    @staticmethod
    def get_user_profile(db: Session, user: User) -> Optional[UserProfile]:
        """Get user profile"""
        return db.query(UserProfile).filter(
            UserProfile.user_id == user.id
        ).first()
    
    @staticmethod
    def update_user_profile(
        db: Session, 
        user: User, 
        profile_update: UserProfileUpdate
    ) -> Dict[str, Any]:
        """Update user profile"""
        try:
            # Get or create profile
            profile = db.query(UserProfile).filter(
                UserProfile.user_id == user.id
            ).first()
            
            if not profile:
                profile = UserProfile(user_id=user.id)
                db.add(profile)
            
            # Update profile fields
            update_data = profile_update.dict(exclude_unset=True)
            for field, value in update_data.items():
                if hasattr(profile, field):
                    setattr(profile, field, value)
            
            profile.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(profile)
            
            return {
                "success": True,
                "message": "Profile updated successfully",
                "profile": profile
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating profile for user {user.id}: {str(e)}")
            return {
                "success": False,
                "message": "Profile update failed",
                "error": str(e)
            }
    
    @staticmethod
    def get_user_with_profile(db: Session, user_id: str) -> Optional[UserWithProfile]:
        """Get user with profile information"""
        user = UserService.get_user_by_id(db, user_id)
        if not user:
            return None
        
        profile = UserService.get_user_profile(db, user)
        
        user_data = UserResponse.from_orm(user)
        return UserWithProfile(
            **user_data.dict(),
            profile=profile
        )
    
    @staticmethod
    def search_users(
        db: Session,
        query: Optional[str] = None,
        is_active: Optional[bool] = None,
        email_verified: Optional[bool] = None,
        page: int = 1,
        per_page: int = 20
    ) -> UserList:
        """Search users with filters"""
        # Base query
        base_query = db.query(User).filter(User.is_deleted == False)
        
        # Apply filters
        if query:
            search_filter = or_(
                User.first_name.ilike(f"%{query}%"),
                User.last_name.ilike(f"%{query}%"),
                User.email.ilike(f"%{query}%"),
                User.phone_number.ilike(f"%{query}%")
            )
            base_query = base_query.filter(search_filter)
        
        if is_active is not None:
            base_query = base_query.filter(User.is_active == is_active)
        
        if email_verified is not None:
            base_query = base_query.filter(User.email_verified == email_verified)
        
        # Get total count
        total = base_query.count()
        
        # Apply pagination
        offset = (page - 1) * per_page
        users = base_query.offset(offset).limit(per_page).all()
        
        # Calculate pages
        pages = (total + per_page - 1) // per_page
        
        return UserList(
            users=[UserResponse.from_orm(user) for user in users],
            total=total,
            page=page,
            per_page=per_page,
            pages=pages
        )
    
    @staticmethod
    def deactivate_user(db: Session, user_id: str) -> Dict[str, Any]:
        """Deactivate user account"""
        try:
            user = UserService.get_user_by_id(db, user_id)
            if not user:
                return {
                    "success": False,
                    "message": "User not found",
                    "error_code": "USER_NOT_FOUND"
                }
            
            user.is_active = False
            user.updated_at = datetime.utcnow()
            db.commit()
            
            return {
                "success": True,
                "message": "User deactivated successfully"
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error deactivating user {user_id}: {str(e)}")
            return {
                "success": False,
                "message": "User deactivation failed",
                "error": str(e)
            }
    
    @staticmethod
    def activate_user(db: Session, user_id: str) -> Dict[str, Any]:
        """Activate user account"""
        try:
            user = UserService.get_user_by_id(db, user_id)
            if not user:
                return {
                    "success": False,
                    "message": "User not found",
                    "error_code": "USER_NOT_FOUND"
                }
            
            user.is_active = True
            user.updated_at = datetime.utcnow()
            db.commit()
            
            return {
                "success": True,
                "message": "User activated successfully"
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error activating user {user_id}: {str(e)}")
            return {
                "success": False,
                "message": "User activation failed",
                "error": str(e)
            }
    
    @staticmethod
    def delete_user(db: Session, user_id: str) -> Dict[str, Any]:
        """Soft delete user account"""
        try:
            user = UserService.get_user_by_id(db, user_id)
            if not user:
                return {
                    "success": False,
                    "message": "User not found",
                    "error_code": "USER_NOT_FOUND"
                }
            
            user.is_deleted = True
            user.deleted_at = datetime.utcnow()
            user.updated_at = datetime.utcnow()
            db.commit()
            
            return {
                "success": True,
                "message": "User deleted successfully"
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting user {user_id}: {str(e)}")
            return {
                "success": False,
                "message": "User deletion failed",
                "error": str(e)
            }
    
    @staticmethod
    def get_user_stats(db: Session) -> UserStats:
        """Get user statistics"""
        now = datetime.utcnow()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        
        # Total users
        total_users = db.query(User).filter(User.is_deleted == False).count()
        
        # Active users
        active_users = db.query(User).filter(
            and_(
                User.is_active == True,
                User.is_deleted == False
            )
        ).count()
        
        # Verified users
        verified_users = db.query(User).filter(
            and_(
                User.email_verified == True,
                User.is_deleted == False
            )
        ).count()
        
        # New users today
        new_users_today = db.query(User).filter(
            and_(
                User.created_at >= today,
                User.is_deleted == False
            )
        ).count()
        
        # New users this week
        new_users_this_week = db.query(User).filter(
            and_(
                User.created_at >= week_ago,
                User.is_deleted == False
            )
        ).count()
        
        # New users this month
        new_users_this_month = db.query(User).filter(
            and_(
                User.created_at >= month_ago,
                User.is_deleted == False
            )
        ).count()
        
        return UserStats(
            total_users=total_users,
            active_users=active_users,
            verified_users=verified_users,
            new_users_today=new_users_today,
            new_users_this_week=new_users_this_week,
            new_users_this_month=new_users_this_month
        )
    
    @staticmethod
    def update_last_activity(db: Session, user: User) -> None:
        """Update user's last activity timestamp"""
        try:
            user.last_login_at = datetime.utcnow()
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating last activity for user {user.id}: {str(e)}")