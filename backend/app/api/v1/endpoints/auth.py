#!/usr/bin/env python3
"""
Authentication endpoints
"""

from datetime import timedelta
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import (
    get_db,
    get_current_user,
    get_current_active_user,
    create_access_token,
    create_refresh_token,
    verify_token,
    get_password_hash,
    verify_password,
    settings,
    get_logger,
    get_cache_manager,
    publish_event,
    EventType
)
from app.models import User
from app.schemas import (
    UserCreate,
    UserResponse,
    Token,
    RefreshToken,
    PasswordReset,
    PasswordResetConfirm,
    EmailVerification
)
from app.services import UserService, EmailService
from app.core.exceptions import (
    AuthenticationError,
    ValidationError,
    UserNotFoundError
)

# Initialize logger
logger = get_logger(__name__)

# Initialize cache manager
cache_manager = get_cache_manager()

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Register a new user
    """
    try:
        # Check if user already exists
        existing_user = await UserService.get_by_email(db, user_data.email)
        if existing_user:
            raise ValidationError("User with this email already exists")
        
        # Create new user
        user = await UserService.create(
            db,
            email=user_data.email,
            password=user_data.password,
            full_name=user_data.full_name,
            phone_number=user_data.phone_number
        )
        
        # Send verification email
        await EmailService.send_verification_email(user.email, user.verification_token)
        
        # Publish user registration event
        await publish_event(
            EventType.USER_REGISTERED,
            {
                "user_id": user.id,
                "email": user.email,
                "ip_address": request.client.host
            },
            user_id=user.id
        )
        
        logger.info(f"New user registered: {user.email}")
        
        return {
            "message": "User registered successfully. Please check your email for verification.",
            "user": user
        }
        
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/login", response_model=Token)
async def login(
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    request: Request = None,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Login user and return access token
    """
    try:
        # Authenticate user
        user = await UserService.authenticate(
            db,
            email=form_data.username,
            password=form_data.password
        )
        
        if not user:
            raise AuthenticationError("Invalid email or password")
        
        if not user.is_active:
            raise AuthenticationError("Account is deactivated")
        
        if not user.is_verified:
            raise AuthenticationError("Please verify your email first")
        
        # Create tokens
        access_token = create_access_token(
            data={"sub": str(user.id), "scopes": user.scopes},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        refresh_token = create_refresh_token(
            data={"sub": str(user.id)},
            expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        )
        
        # Store refresh token in cache
        await cache_manager.set(
            f"refresh_token:{user.id}",
            refresh_token,
            ttl=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600
        )
        
        # Update last login
        await UserService.update_last_login(db, user.id)
        
        # Set secure cookie for refresh token
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
            httponly=True,
            secure=not settings.DEBUG,
            samesite="lax"
        )
        
        # Publish login event
        await publish_event(
            EventType.USER_LOGIN,
            {
                "user_id": user.id,
                "email": user.email,
                "ip_address": request.client.host if request else None
            },
            user_id=user.id
        )
        
        logger.info(f"User logged in: {user.email}")
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": user
        }
        
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    token_data: RefreshToken,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Refresh access token using refresh token
    """
    try:
        # Verify refresh token
        payload = verify_token(token_data.refresh_token, token_type="refresh")
        user_id = payload.get("sub")
        
        if not user_id:
            raise AuthenticationError("Invalid refresh token")
        
        # Check if refresh token exists in cache
        cached_token = await cache_manager.get(f"refresh_token:{user_id}")
        if not cached_token or cached_token != token_data.refresh_token:
            raise AuthenticationError("Invalid or expired refresh token")
        
        # Get user
        user = await UserService.get_by_id(db, int(user_id))
        if not user or not user.is_active:
            raise AuthenticationError("User not found or inactive")
        
        # Create new access token
        access_token = create_access_token(
            data={"sub": str(user.id), "scopes": user.scopes},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }
        
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


@router.post("/logout")
async def logout(
    response: Response,
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, str]:
    """
    Logout user and invalidate tokens
    """
    try:
        # Remove refresh token from cache
        await cache_manager.delete(f"refresh_token:{current_user.id}")
        
        # Clear refresh token cookie
        response.delete_cookie("refresh_token")
        
        # Publish logout event
        await publish_event(
            EventType.USER_LOGOUT,
            {"user_id": current_user.id, "email": current_user.email},
            user_id=current_user.id
        )
        
        logger.info(f"User logged out: {current_user.email}")
        
        return {"message": "Successfully logged out"}
        
    except Exception as e:
        logger.error(f"Logout error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Logout failed"
        )


@router.post("/verify-email")
async def verify_email(
    verification_data: EmailVerification,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Verify user email address
    """
    try:
        # Find user by verification token
        user = await UserService.get_by_verification_token(
            db, verification_data.token
        )
        
        if not user:
            raise NotFoundError("Invalid verification token")
        
        if user.is_verified:
            return {"message": "Email already verified"}
        
        # Verify email
        await UserService.verify_email(db, user.id)
        
        # Publish email verification event
        await publish_event(
            EventType.EMAIL_VERIFIED,
            {"user_id": user.id, "email": user.email},
            user_id=user.id
        )
        
        logger.info(f"Email verified: {user.email}")
        
        return {"message": "Email verified successfully"}
        
    except Exception as e:
        logger.error(f"Email verification error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/resend-verification")
async def resend_verification(
    email: str,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Resend email verification
    """
    try:
        user = await UserService.get_by_email(db, email)
        if not user:
            raise NotFoundError("User not found")
        
        if user.is_verified:
            return {"message": "Email already verified"}
        
        # Generate new verification token
        await UserService.generate_verification_token(db, user.id)
        
        # Send verification email
        await EmailService.send_verification_email(
            user.email, user.verification_token
        )
        
        return {"message": "Verification email sent"}
        
    except Exception as e:
        logger.error(f"Resend verification error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/forgot-password")
async def forgot_password(
    reset_data: PasswordReset,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Request password reset
    """
    try:
        user = await UserService.get_by_email(db, reset_data.email)
        if not user:
            # Don't reveal if email exists
            return {"message": "If email exists, reset link will be sent"}
        
        # Generate reset token
        reset_token = await UserService.generate_reset_token(db, user.id)
        
        # Send reset email
        await EmailService.send_password_reset_email(
            user.email, reset_token
        )
        
        logger.info(f"Password reset requested: {user.email}")
        
        return {"message": "If email exists, reset link will be sent"}
        
    except Exception as e:
        logger.error(f"Password reset request error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password reset request failed"
        )


@router.post("/reset-password")
async def reset_password(
    reset_data: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Reset password using reset token
    """
    try:
        # Find user by reset token
        user = await UserService.get_by_reset_token(db, reset_data.token)
        if not user:
            raise ValidationError("Invalid or expired reset token")
        
        # Update password
        await UserService.update_password(
            db, user.id, reset_data.new_password
        )
        
        # Invalidate all refresh tokens
        await cache_manager.delete(f"refresh_token:{user.id}")
        
        # Publish password reset event
        await publish_event(
            EventType.PASSWORD_RESET,
            {"user_id": user.id, "email": user.email},
            user_id=user.id
        )
        
        logger.info(f"Password reset completed: {user.email}")
        
        return {"message": "Password reset successfully"}
        
    except Exception as e:
        logger.error(f"Password reset error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Get current user information
    """
    return current_user


@router.post("/change-password")
async def change_password(
    current_password: str,
    new_password: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Change user password
    """
    try:
        # Verify current password
        if not verify_password(current_password, current_user.hashed_password):
            raise AuthenticationError("Invalid current password")
        
        # Update password
        await UserService.update_password(db, current_user.id, new_password)
        
        # Invalidate all refresh tokens
        await cache_manager.delete(f"refresh_token:{current_user.id}")
        
        # Publish password change event
        await publish_event(
            EventType.PASSWORD_CHANGED,
            {"user_id": current_user.id, "email": current_user.email},
            user_id=current_user.id
        )
        
        logger.info(f"Password changed: {current_user.email}")
        
        return {"message": "Password changed successfully"}
        
    except Exception as e:
        logger.error(f"Password change error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )