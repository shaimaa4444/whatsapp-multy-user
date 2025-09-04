from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import secrets
import hashlib

from app.models.user import User
from app.core.security import (
    verify_password, 
    get_password_hash, 
    create_access_token, 
    create_refresh_token,
    create_verification_token,
    create_password_reset_token,
    verify_token
)
from app.core.config import settings
from app.core.logging import get_logger
from app.services.email import EmailService
from app.schemas.auth import UserRegister, UserLogin, UserResponse

logger = get_logger(__name__)

class AuthService:
    """Authentication service"""
    
    @staticmethod
    async def register_user(
        db: Session, 
        user_data: UserRegister
    ) -> Dict[str, Any]:
        """Register a new user"""
        try:
            # Check if user already exists
            existing_user = db.query(User).filter(
                and_(
                    User.email == user_data.email,
                    User.is_deleted == False
                )
            ).first()
            
            if existing_user:
                return {
                    "success": False,
                    "message": "User with this email already exists",
                    "error_code": "USER_EXISTS"
                }
            
            # Check phone number
            existing_phone = db.query(User).filter(
                and_(
                    User.phone_number == user_data.phone_number,
                    User.is_deleted == False
                )
            ).first()
            
            if existing_phone:
                return {
                    "success": False,
                    "message": "User with this phone number already exists",
                    "error_code": "PHONE_EXISTS"
                }
            
            # Create new user
            hashed_password = get_password_hash(user_data.password)
            
            new_user = User(
                email=user_data.email,
                phone_number=user_data.phone_number,
                hashed_password=hashed_password,
                first_name=user_data.first_name,
                last_name=user_data.last_name,
                language=user_data.language or "ar",
                is_active=True,
                email_verified=False,
                phone_verified=False
            )
            
            db.add(new_user)
            db.commit()
            db.refresh(new_user)
            
            # Generate verification token
            verification_token = create_verification_token(new_user.email)
            
            # Send verification email
            email_sent = await EmailService.send_verification_email(
                email=new_user.email,
                token=verification_token,
                user_name=new_user.full_name
            )
            
            if not email_sent:
                logger.warning(f"Failed to send verification email to {new_user.email}")
            
            return {
                "success": True,
                "message": "User registered successfully",
                "user_id": new_user.id,
                "email_sent": email_sent
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error registering user: {str(e)}")
            return {
                "success": False,
                "message": "Registration failed",
                "error": str(e)
            }
    
    @staticmethod
    async def login_user(
        db: Session, 
        login_data: UserLogin
    ) -> Dict[str, Any]:
        """Authenticate user login"""
        try:
            # Find user by email
            user = db.query(User).filter(
                and_(
                    User.email == login_data.email,
                    User.is_deleted == False
                )
            ).first()
            
            if not user:
                return {
                    "success": False,
                    "message": "Invalid email or password",
                    "error_code": "INVALID_CREDENTIALS"
                }
            
            # Verify password
            if not verify_password(login_data.password, user.hashed_password):
                return {
                    "success": False,
                    "message": "Invalid email or password",
                    "error_code": "INVALID_CREDENTIALS"
                }
            
            # Check if user is active
            if not user.is_active:
                return {
                    "success": False,
                    "message": "Account is deactivated",
                    "error_code": "ACCOUNT_DEACTIVATED"
                }
            
            # Update last login
            user.last_login_at = datetime.utcnow()
            db.commit()
            
            # Generate tokens
            access_token = create_access_token(data={"sub": user.email})
            refresh_token = create_refresh_token(data={"sub": user.email})
            
            return {
                "success": True,
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer",
                "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
                "user": UserResponse.from_orm(user)
            }
            
        except Exception as e:
            logger.error(f"Error during login: {str(e)}")
            return {
                "success": False,
                "message": "Login failed",
                "error": str(e)
            }
    
    @staticmethod
    async def refresh_token(
        db: Session, 
        refresh_token: str
    ) -> Dict[str, Any]:
        """Refresh access token"""
        try:
            # Verify refresh token
            payload = verify_token(refresh_token)
            if not payload:
                return {
                    "success": False,
                    "message": "Invalid refresh token",
                    "error_code": "INVALID_TOKEN"
                }
            
            email = payload.get("sub")
            if not email:
                return {
                    "success": False,
                    "message": "Invalid token payload",
                    "error_code": "INVALID_TOKEN"
                }
            
            # Find user
            user = db.query(User).filter(
                and_(
                    User.email == email,
                    User.is_active == True,
                    User.is_deleted == False
                )
            ).first()
            
            if not user:
                return {
                    "success": False,
                    "message": "User not found",
                    "error_code": "USER_NOT_FOUND"
                }
            
            # Generate new tokens
            new_access_token = create_access_token(data={"sub": user.email})
            new_refresh_token = create_refresh_token(data={"sub": user.email})
            
            return {
                "success": True,
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "token_type": "bearer",
                "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            }
            
        except Exception as e:
            logger.error(f"Error refreshing token: {str(e)}")
            return {
                "success": False,
                "message": "Token refresh failed",
                "error": str(e)
            }
    
    @staticmethod
    async def verify_email(
        db: Session, 
        token: str
    ) -> Dict[str, Any]:
        """Verify user email"""
        try:
            # Verify token
            payload = verify_token(token)
            if not payload:
                return {
                    "success": False,
                    "message": "Invalid or expired verification token",
                    "error_code": "INVALID_TOKEN"
                }
            
            email = payload.get("sub")
            if not email:
                return {
                    "success": False,
                    "message": "Invalid token payload",
                    "error_code": "INVALID_TOKEN"
                }
            
            # Find user
            user = db.query(User).filter(
                and_(
                    User.email == email,
                    User.is_deleted == False
                )
            ).first()
            
            if not user:
                return {
                    "success": False,
                    "message": "User not found",
                    "error_code": "USER_NOT_FOUND"
                }
            
            if user.email_verified:
                return {
                    "success": False,
                    "message": "Email already verified",
                    "error_code": "ALREADY_VERIFIED"
                }
            
            # Update user
            user.email_verified = True
            user.email_verified_at = datetime.utcnow()
            db.commit()
            
            # Send welcome email
            await EmailService.send_welcome_email(
                email=user.email,
                user_name=user.full_name
            )
            
            return {
                "success": True,
                "message": "Email verified successfully"
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error verifying email: {str(e)}")
            return {
                "success": False,
                "message": "Email verification failed",
                "error": str(e)
            }
    
    @staticmethod
    async def request_password_reset(
        db: Session, 
        email: str
    ) -> Dict[str, Any]:
        """Request password reset"""
        try:
            # Find user
            user = db.query(User).filter(
                and_(
                    User.email == email,
                    User.is_deleted == False
                )
            ).first()
            
            if not user:
                # Don't reveal if user exists or not
                return {
                    "success": True,
                    "message": "If the email exists, a reset link has been sent"
                }
            
            # Generate reset token
            reset_token = create_password_reset_token(user.email)
            
            # Send reset email
            email_sent = await EmailService.send_password_reset_email(
                email=user.email,
                token=reset_token,
                user_name=user.full_name
            )
            
            return {
                "success": True,
                "message": "If the email exists, a reset link has been sent",
                "email_sent": email_sent
            }
            
        except Exception as e:
            logger.error(f"Error requesting password reset: {str(e)}")
            return {
                "success": False,
                "message": "Password reset request failed",
                "error": str(e)
            }
    
    @staticmethod
    async def reset_password(
        db: Session, 
        token: str, 
        new_password: str
    ) -> Dict[str, Any]:
        """Reset user password"""
        try:
            # Verify token
            payload = verify_token(token)
            if not payload:
                return {
                    "success": False,
                    "message": "Invalid or expired reset token",
                    "error_code": "INVALID_TOKEN"
                }
            
            email = payload.get("sub")
            if not email:
                return {
                    "success": False,
                    "message": "Invalid token payload",
                    "error_code": "INVALID_TOKEN"
                }
            
            # Find user
            user = db.query(User).filter(
                and_(
                    User.email == email,
                    User.is_deleted == False
                )
            ).first()
            
            if not user:
                return {
                    "success": False,
                    "message": "User not found",
                    "error_code": "USER_NOT_FOUND"
                }
            
            # Update password
            user.hashed_password = get_password_hash(new_password)
            user.updated_at = datetime.utcnow()
            db.commit()
            
            return {
                "success": True,
                "message": "Password reset successfully"
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error resetting password: {str(e)}")
            return {
                "success": False,
                "message": "Password reset failed",
                "error": str(e)
            }
    
    @staticmethod
    async def change_password(
        db: Session, 
        user: User, 
        current_password: str, 
        new_password: str
    ) -> Dict[str, Any]:
        """Change user password"""
        try:
            # Verify current password
            if not verify_password(current_password, user.hashed_password):
                return {
                    "success": False,
                    "message": "Current password is incorrect",
                    "error_code": "INVALID_PASSWORD"
                }
            
            # Update password
            user.hashed_password = get_password_hash(new_password)
            user.updated_at = datetime.utcnow()
            db.commit()
            
            return {
                "success": True,
                "message": "Password changed successfully"
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error changing password: {str(e)}")
            return {
                "success": False,
                "message": "Password change failed",
                "error": str(e)
            }