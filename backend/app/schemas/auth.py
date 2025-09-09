from pydantic import BaseModel, EmailStr, validator, Field
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    """Base user schema"""
    email: EmailStr
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    language: Optional[str] = 'ar'
    timezone: Optional[str] = 'Asia/Damascus'

class UserCreate(UserBase):
    """Schema for user registration"""
    password: str = Field(..., min_length=8, max_length=100)
    confirm_password: str
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    
    @validator('confirm_password')
    def passwords_match(cls, v, values, **kwargs):
        if 'password' in values and v != values['password']:
            raise ValueError('Passwords do not match')
        return v
    
    @validator('password')
    def validate_password(cls, v):
        """Validate password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        has_upper = any(c.isupper() for c in v)
        has_lower = any(c.islower() for c in v)
        has_digit = any(c.isdigit() for c in v)
        has_special = any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in v)
        
        if not (has_upper and has_lower and has_digit):
            raise ValueError(
                'Password must contain at least one uppercase letter, '
                'one lowercase letter, and one digit'
            )
        
        return v
    
    @validator('username')
    def validate_username(cls, v):
        if v is not None:
            if len(v) < 3:
                raise ValueError('Username must be at least 3 characters long')
            if not v.replace('_', '').replace('-', '').isalnum():
                raise ValueError('Username can only contain letters, numbers, hyphens, and underscores')
        return v

# Alias for backward compatibility
UserRegister = UserCreate

class UserLogin(BaseModel):
    """Schema for user login"""
    username: str  # Can be email or username
    password: str
    remember_me: Optional[bool] = False

class UserResponse(BaseModel):
    """Schema for user response"""
    id: int
    email: EmailStr
    username: Optional[str]
    is_active: bool
    is_verified: bool
    is_superuser: bool
    created_at: datetime
    updated_at: Optional[datetime]
    last_login: Optional[datetime]
    
    # Profile information
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    language: Optional[str] = 'ar'
    timezone: Optional[str] = 'Asia/Damascus'
    
    # Subscription info
    subscription_status: Optional[str] = None
    subscription_plan: Optional[str] = None
    
    class Config:
        from_attributes = True
        
    @classmethod
    def from_orm(cls, user):
        """Create UserResponse from User ORM object"""
        data = {
            'id': user.id,
            'email': user.email,
            'username': user.username,
            'is_active': user.is_active,
            'is_verified': user.is_verified,
            'is_superuser': user.is_superuser,
            'created_at': user.created_at,
            'updated_at': user.updated_at,
            'last_login': user.last_login,
        }
        
        # Add profile information if available
        if hasattr(user, 'profile') and user.profile:
            data.update({
                'first_name': user.profile.first_name,
                'last_name': user.profile.last_name,
                'phone': user.profile.phone,
                'avatar_url': user.profile.avatar_url,
                'language': user.profile.language,
                'timezone': user.profile.timezone,
            })
        
        # Add subscription information if available
        if hasattr(user, 'subscription') and user.subscription:
            data.update({
                'subscription_status': user.subscription.status.value if user.subscription.status else None,
                'subscription_plan': user.subscription.plan.name if user.subscription.plan else None,
            })
        
        return cls(**data)

class Token(BaseModel):
    """Schema for authentication token"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: UserResponse

class TokenData(BaseModel):
    """Schema for token data"""
    email: Optional[str] = None
    user_id: Optional[int] = None
    scopes: list[str] = []

class RefreshToken(BaseModel):
    """Schema for refresh token request"""
    refresh_token: str

class EmailVerification(BaseModel):
    """Schema for email verification"""
    token: str

class PasswordReset(BaseModel):
    """Schema for password reset request"""
    email: EmailStr

class PasswordResetConfirm(BaseModel):
    """Schema for password reset confirmation"""
    token: str
    new_password: str = Field(..., min_length=8, max_length=100)
    confirm_password: str
    
    @validator('confirm_password')
    def passwords_match(cls, v, values, **kwargs):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v
    
    @validator('new_password')
    def validate_password(cls, v):
        """Validate password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        has_upper = any(c.isupper() for c in v)
        has_lower = any(c.islower() for c in v)
        has_digit = any(c.isdigit() for c in v)
        
        if not (has_upper and has_lower and has_digit):
            raise ValueError(
                'Password must contain at least one uppercase letter, '
                'one lowercase letter, and one digit'
            )
        
        return v

class ChangePassword(BaseModel):
    """Schema for changing password"""
    old_password: str
    new_password: str = Field(..., min_length=8, max_length=100)
    confirm_password: str
    
    @validator('confirm_password')
    def passwords_match(cls, v, values, **kwargs):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v
    
    @validator('new_password')
    def validate_password(cls, v):
        """Validate password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        has_upper = any(c.isupper() for c in v)
        has_lower = any(c.islower() for c in v)
        has_digit = any(c.isdigit() for c in v)
        
        if not (has_upper and has_lower and has_digit):
            raise ValueError(
                'Password must contain at least one uppercase letter, '
                'one lowercase letter, and one digit'
            )
        
        return v

class DeleteAccount(BaseModel):
    """Schema for account deletion"""
    password: str
    confirmation: str = Field(..., pattern=r'^DELETE$')
    
    @validator('confirmation')
    def validate_confirmation(cls, v):
        if v != 'DELETE':
            raise ValueError('Please type DELETE to confirm account deletion')
        return v

class OAuth2Login(BaseModel):
    """Schema for OAuth2 login"""
    provider: str = Field(..., pattern=r'^(google|github|facebook)$')
    code: str
    state: Optional[str] = None
    redirect_uri: str

class OAuth2Response(BaseModel):
    """Schema for OAuth2 response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
    is_new_user: bool = False

class APIKeyCreate(BaseModel):
    """Schema for creating API key"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    expires_at: Optional[datetime] = None
    scopes: list[str] = []

class APIKeyResponse(BaseModel):
    """Schema for API key response"""
    id: int
    name: str
    description: Optional[str]
    key: str  # Only returned on creation
    prefix: str
    created_at: datetime
    expires_at: Optional[datetime]
    last_used: Optional[datetime]
    is_active: bool
    scopes: list[str]
    
    class Config:
        from_attributes = True

class APIKeyList(BaseModel):
    """Schema for listing API keys (without the actual key)"""
    id: int
    name: str
    description: Optional[str]
    prefix: str
    created_at: datetime
    expires_at: Optional[datetime]
    last_used: Optional[datetime]
    is_active: bool
    scopes: list[str]
    
    class Config:
        from_attributes = True