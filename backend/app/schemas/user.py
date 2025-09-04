from pydantic import BaseModel, EmailStr, validator, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum

class UserProfileUpdate(BaseModel):
    """Schema for updating user profile"""
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = Field(None, pattern=r'^(male|female|other)$')
    bio: Optional[str] = Field(None, max_length=500)
    website: Optional[str] = Field(None, max_length=200)
    location: Optional[str] = Field(None, max_length=100)
    language: Optional[str] = Field(None, max_length=10)
    timezone: Optional[str] = Field(None, max_length=50)
    
    # Business information
    company_name: Optional[str] = Field(None, max_length=200)
    company_size: Optional[str] = Field(None, pattern=r'^(1-10|11-50|51-200|201-500|500+)$')
    industry: Optional[str] = Field(None, max_length=100)
    job_title: Optional[str] = Field(None, max_length=100)
    
    # WhatsApp settings
    whatsapp_number: Optional[str] = Field(None, max_length=20)
    whatsapp_business_name: Optional[str] = Field(None, max_length=100)
    
    @validator('phone', 'whatsapp_number')
    def validate_phone(cls, v):
        if v is not None:
            # Remove all non-digit characters
            digits_only = ''.join(filter(str.isdigit, v))
            if len(digits_only) < 8 or len(digits_only) > 15:
                raise ValueError('Phone number must be between 8 and 15 digits')
        return v
    
    @validator('website')
    def validate_website(cls, v):
        if v is not None and v.strip():
            if not v.startswith(('http://', 'https://')):
                v = 'https://' + v
        return v

class UserPreferencesUpdate(BaseModel):
    """Schema for updating user preferences"""
    language: Optional[str] = Field(None, max_length=10)
    timezone: Optional[str] = Field(None, max_length=50)
    theme: Optional[str] = Field(None, pattern=r'^(light|dark|auto)$')
    
    # Notification preferences
    email_notifications: Optional[bool] = True
    sms_notifications: Optional[bool] = False
    push_notifications: Optional[bool] = True
    marketing_emails: Optional[bool] = False
    
    # WhatsApp preferences
    auto_reply_enabled: Optional[bool] = False
    auto_reply_message: Optional[str] = Field(None, max_length=500)
    business_hours_enabled: Optional[bool] = False
    business_hours_start: Optional[str] = Field(None, pattern=r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$')
    business_hours_end: Optional[str] = Field(None, pattern=r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$')
    
    class Config:
        from_attributes = True

class UserProfileResponse(BaseModel):
    """Schema for user profile response"""
    id: int
    email: EmailStr
    first_name: Optional[str]
    last_name: Optional[str]
    phone: Optional[str]
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime]
    
    # Profile information
    date_of_birth: Optional[datetime]
    gender: Optional[str]
    bio: Optional[str]
    avatar_url: Optional[str]
    website: Optional[str]
    location: Optional[str]
    language: Optional[str]
    timezone: Optional[str]
    
    # Business information
    company_name: Optional[str]
    company_size: Optional[str]
    industry: Optional[str]
    job_title: Optional[str]
    
    # WhatsApp settings
    whatsapp_number: Optional[str]
    whatsapp_business_name: Optional[str]
    whatsapp_verified: bool = False
    
    # Subscription information
    subscription_plan: Optional[str]
    subscription_status: Optional[str]
    subscription_expires_at: Optional[datetime]
    
    class Config:
        from_attributes = True

    @classmethod
    def from_orm(cls, user):
        """Create UserProfileResponse from ORM user object"""
        return cls(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            phone=user.phone,
            is_active=user.is_active,
            is_verified=user.is_verified,
            created_at=user.created_at,
            updated_at=user.updated_at,
            last_login=user.last_login,
            date_of_birth=user.date_of_birth,
            gender=user.gender,
            bio=user.bio,
            avatar_url=user.avatar_url,
            website=user.website,
            location=user.location,
            language=user.language,
            timezone=user.timezone,
            company_name=user.company_name,
            company_size=user.company_size,
            industry=user.industry,
            job_title=user.job_title,
            whatsapp_number=user.whatsapp_number,
            whatsapp_business_name=user.whatsapp_business_name,
            whatsapp_verified=user.whatsapp_verified,
            subscription_plan=user.subscription_plan,
            subscription_status=user.subscription_status,
            subscription_expires_at=user.subscription_expires_at
        )

class UserListResponse(BaseModel):
    """Schema for user list response"""
    id: int
    email: EmailStr
    first_name: Optional[str]
    last_name: Optional[str]
    is_active: bool
    is_verified: bool
    created_at: datetime
    last_login: Optional[datetime]
    subscription_plan: Optional[str]
    subscription_status: Optional[str]
    
    class Config:
        from_attributes = True

class UserStatsResponse(BaseModel):
    """Schema for user statistics response"""
    total_users: int
    active_users: int
    verified_users: int
    new_users_today: int
    new_users_this_week: int
    new_users_this_month: int
    users_by_plan: dict
    users_by_status: dict
    
    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    """Schema for creating a new user"""
    email: EmailStr
    password: str = Field(..., min_length=8)
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v
    
    @validator('phone')
    def validate_phone(cls, v):
        if v is not None:
            # Remove all non-digit characters
            digits_only = ''.join(filter(str.isdigit, v))
            if len(digits_only) < 8 or len(digits_only) > 15:
                raise ValueError('Phone number must be between 8 and 15 digits')
        return v

class UserLogin(BaseModel):
    """Schema for user login"""
    email: EmailStr
    password: str
    remember_me: bool = False

class UserPasswordReset(BaseModel):
    """Schema for password reset request"""
    email: EmailStr

class UserPasswordResetConfirm(BaseModel):
    """Schema for password reset confirmation"""
    token: str
    new_password: str = Field(..., min_length=8)
    
    @validator('new_password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v

class UserEmailVerification(BaseModel):
    """Schema for email verification"""
    token: str

class UserPasswordChange(BaseModel):
    """Schema for changing password"""
    current_password: str
    new_password: str = Field(..., min_length=8)
    
    @validator('new_password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v

class UserSubscriptionUpdate(BaseModel):
    """Schema for updating user subscription"""
    plan: str = Field(..., pattern=r'^(free|basic|premium|enterprise)$')
    billing_cycle: str = Field(..., pattern=r'^(monthly|yearly)$')
    
class UserRole(str, Enum):
    """User roles enum"""
    ADMIN = "admin"
    USER = "user"
    MODERATOR = "moderator"

class UserRoleUpdate(BaseModel):
    """Schema for updating user role"""
    role: UserRole

class UserBanUpdate(BaseModel):
    """Schema for banning/unbanning user"""
    is_banned: bool
    ban_reason: Optional[str] = Field(None, max_length=500)
    ban_expires_at: Optional[datetime] = None

class UserActivityLog(BaseModel):
    """Schema for user activity log"""
    id: int
    user_id: int
    action: str
    details: Optional[dict]
    ip_address: Optional[str]
    user_agent: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserSession(BaseModel):
    """Schema for user session"""
    id: str
    user_id: int
    device_info: Optional[str]
    ip_address: Optional[str]
    location: Optional[str]
    created_at: datetime
    expires_at: Optional[datetime]
    last_used: Optional[datetime]
    is_active: bool
    
    class Config:
        from_attributes = True

class UserNotification(BaseModel):
    """Schema for user notification"""
    id: int
    user_id: int
    title: str
    message: str
    type: str
    is_read: bool = False
    created_at: datetime
    read_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class NotificationSettings(BaseModel):
    """Schema for notification settings"""
    email_notifications: bool = True
    sms_notifications: bool = False
    push_notifications: bool = True
    
    class Config:
        from_attributes = True

class UserApiKey(BaseModel):
    """Schema for user API key"""
    id: int
    user_id: int
    name: str
    key_hash: str
    permissions: List[str]
    created_at: datetime
    expires_at: Optional[datetime]
    last_used: Optional[datetime]
    is_active: bool
    rate_limit: Optional[int]
    usage_count: int = 0
    
    class Config:
        from_attributes = True


# Aliases for backward compatibility
UserUpdate = UserProfileUpdate
UserWithProfile = UserProfileResponse
UserList = UserListResponse
UserStats = UserStatsResponse
UserResponse = UserProfileResponse