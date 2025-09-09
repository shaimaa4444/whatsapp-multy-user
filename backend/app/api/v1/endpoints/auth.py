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
from app.core.security import (
    revoke_token,
    get_token_info,
    validate_token_strength,
    is_token_blacklisted,
    create_email_verification_token,
    verify_email_token,
    create_password_reset_token,
    verify_password_reset_token
)
from datetime import datetime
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
    UserNotFoundError,
    RecordNotFoundError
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
) -> UserResponse:
    """
    Register a new user
    """
    try:
        logger.info(f"Registration attempt for email: {user_data.email}")
        
        # Check if user already exists
        existing_user = await UserService.get_by_email(db, user_data.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create new user
        user = await UserService.create(
            db=db,
            email=user_data.email,
            password=user_data.password,
            full_name=user_data.full_name,
            phone_number=user_data.phone_number
        )
        
        # Setup email verification
        if settings.EMAIL_VERIFICATION_ENABLED:
            # TODO: Send verification email
            pass
        
        # TODO: Publish user registration event
        # await publish_event(EventType.USER_REGISTERED, {"user_id": user.id})
        
        logger.info(f"New user registered: {user.email}")
        
        return UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            is_active=user.is_active,
            is_verified=user.is_verified,
            is_superuser=user.is_superuser,
            created_at=user.created_at,
            updated_at=user.updated_at,
            last_login=user.last_login,
            first_name=None,  # Will be set in profile later
            last_name=None,   # Will be set in profile later
            phone=user_data.phone_number,
            avatar_url=None,
            language='ar',
            timezone='Asia/Damascus',
            subscription_status=None,
            subscription_plan=None
        )
        
    except Exception as e:
        logger.error(f"Registration failed for {user_data.email}: {str(e)}")
        logger.error(f"Exception type: {type(e).__name__}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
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
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, str]:
    """
    Logout user and invalidate tokens
    """
    try:
        # Get token from Authorization header
        authorization: str = request.headers.get("Authorization")
        if authorization and authorization.startswith("Bearer "):
            token = authorization.split(" ")[1]
            
            # Revoke the current access token
            from app.core.security import revoke_token
            revoke_token(token)
        
        # Remove refresh token from cache
        await cache_manager.delete(f"refresh_token:{current_user.id}")
        
        # Clear refresh token cookie
        response.delete_cookie("refresh_token")
        
        # Publish logout event
        await publish_event(
            EventType.USER_LOGOUT,
            {
                "user_id": current_user.id, 
                "email": current_user.email,
                "token_revoked": True
            },
            user_id=current_user.id
        )
        
        logger.info(f"User logged out: {current_user.email}")
        
        return {"message": "Successfully logged out and token revoked"}
        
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
            raise RecordNotFoundError("Invalid verification token")
        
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
            raise RecordNotFoundError("User not found")
        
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


@router.post("/revoke-token")
async def revoke_token_endpoint(
    request: Request,
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, str]:
    """
    Revoke current access token
    """
    try:
        # Get token from Authorization header
        authorization: str = request.headers.get("Authorization")
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No token provided"
            )
        
        token = authorization.split(" ")[1]
        
        # Revoke the token
        from app.core.security import revoke_token
        revoke_token(token)
        
        # Publish token revocation event
        await publish_event(
            EventType.TOKEN_REVOKED,
            {"user_id": current_user.id, "email": current_user.email},
            user_id=current_user.id
        )
        
        logger.info(f"Token revoked for user: {current_user.email}")
        
        return {"message": "Token revoked successfully"}
            
    except Exception as e:
        logger.error(f"Token revocation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token revocation failed"
        )


@router.get("/token-info")
async def get_token_info_endpoint(
    request: Request,
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, Any]:
    """
    Get current token information
    """
    try:
        # Get token from Authorization header
        authorization: str = request.headers.get("Authorization")
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No token provided"
            )
        
        token = authorization.split(" ")[1]
        
        # Get token info
        payload = verify_token(token)
        
        return {
            "token_info": {
                "user_id": payload.get("sub"),
                "issued_at": payload.get("iat"),
                "expires_at": payload.get("exp"),
                "token_type": payload.get("type", "access"),
                "scopes": payload.get("scopes", []),
                "jti": payload.get("jti")
            },
            "user_info": {
                "id": current_user.id,
                "email": current_user.email,
                "username": current_user.username,
                "is_active": current_user.is_active,
                "is_verified": current_user.is_verified
            }
        }
        
    except Exception as e:
        logger.error(f"Token info error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get token information"
        )


@router.get("/active-tokens")
async def list_active_tokens(
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, Any]:
    """
    List active refresh tokens for current user
    """
    try:
        # Get active refresh tokens from cache
        refresh_token = await cache_manager.get(f"refresh_token:{current_user.id}")
        
        active_tokens = []
        if refresh_token:
            try:
                payload = verify_token(refresh_token, token_type="refresh")
                active_tokens.append({
                    "type": "refresh",
                    "issued_at": payload.get("iat"),
                    "expires_at": payload.get("exp"),
                    "jti": payload.get("jti")
                })
            except:
                # Token is invalid, remove from cache
                await cache_manager.delete(f"refresh_token:{current_user.id}")
        
        return {
            "active_tokens": active_tokens,
            "total_count": len(active_tokens)
        }
        
    except Exception as e:
        logger.error(f"List active tokens error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list active tokens"
        )


@router.post("/validate-token")
async def validate_token(
    token: str,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Validate JWT token and return user information
    """
    try:
        # Verify token
        payload = verify_token(token)
        user_id = payload.get("sub")
        token_type = payload.get("type", "access")
        
        if not user_id:
            raise AuthenticationError("Invalid token: missing user ID")
        
        if token_type != "access":
            raise AuthenticationError("Invalid token type")
        
        # Get user from database
        user = await UserService.get_by_id(db, int(user_id))
        if not user:
            raise AuthenticationError("User not found")
        
        if not user.is_active:
            raise AuthenticationError("User account is deactivated")
        
        # Return validation result
        return {
            "success": True,
            "valid": True,
            "user": {
                "id": user.id,
                "email": user.email,
                "username": user.username,
                "is_active": user.is_active,
                "is_verified": user.is_verified,
                "is_superuser": user.is_superuser,
                "scopes": payload.get("scopes", []),
                "created_at": user.created_at.isoformat(),
                "last_login": user.last_login.isoformat() if user.last_login else None
            },
            "token_info": {
                "type": token_type,
                "issued_at": payload.get("iat"),
                "expires_at": payload.get("exp"),
                "scopes": payload.get("scopes", [])
            }
        }
        
    except Exception as e:
        logger.error(f"Token validation error: {str(e)}")
        return {
            "success": False,
            "valid": False,
            "error": str(e),
            "user": None,
            "token_info": None
        }


@router.post("/validate-api-key")
async def validate_api_key(
    api_key: str,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Validate API key and return user information
    """
    try:
        # Get user by API key
        user = await UserService.get_by_api_key(db, api_key)
        if not user:
            raise AuthenticationError("Invalid API key")
        
        if not user.is_active:
            raise AuthenticationError("User account is deactivated")
        
        # Return validation result
        return {
            "success": True,
            "valid": True,
            "user": {
                "id": user.id,
                "email": user.email,
                "username": user.username,
                "is_active": user.is_active,
                "is_verified": user.is_verified,
                "is_superuser": user.is_superuser,
                "created_at": user.created_at.isoformat(),
                "last_login": user.last_login.isoformat() if user.last_login else None
            }
        }
        
    except Exception as e:
        logger.error(f"API key validation error: {str(e)}")
        return {
            "success": False,
            "valid": False,
            "error": str(e),
            "user": None
        }


@router.post("/revoke-all-tokens")
async def revoke_all_tokens(
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, str]:
    """
    Revoke all refresh tokens for current user
    """
    try:
        # Remove all refresh tokens from cache
        await cache_manager.delete(f"refresh_token:{current_user.id}")
        
        # Publish event
        await publish_event(
            EventType.ALL_TOKENS_REVOKED,
            {"user_id": current_user.id, "email": current_user.email},
            user_id=current_user.id
        )
        
        logger.info(f"All tokens revoked for user: {current_user.email}")
        
        return {"message": "All tokens revoked successfully"}
        
    except Exception as e:
        logger.error(f"Revoke all tokens error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to revoke all tokens"
        )