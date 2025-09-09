from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

from app.database import Base

class User(Base):
    """User model for authentication and basic info"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(50), unique=True, index=True, nullable=True)
    hashed_password = Column(String(255), nullable=False)
    
    # User status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_superuser = Column(Boolean, default=False)
    
    # OAuth fields
    oauth_provider = Column(String(50), nullable=True)  # google, github, etc.
    oauth_id = Column(String(255), nullable=True)
    
    # Stripe customer ID
    stripe_customer_id = Column(String(255), unique=True, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # Email verification
    email_verification_token = Column(String(255), nullable=True)
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    
    # Password reset
    password_reset_token = Column(String(255), nullable=True)
    password_reset_expires = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    profile = relationship("UserProfile", uselist=False, cascade="all, delete-orphan")  # Removed back_populates temporarily
    # Note: Other relationships commented out temporarily to avoid circular import issues
    # subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")
    # conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    # file_uploads = relationship("FileUpload", back_populates="user", cascade="all, delete-orphan")
    # whatsapp_connections = relationship("WhatsAppConnection", back_populates="user", cascade="all, delete-orphan")
    # ai_usage = relationship("AIUsage", back_populates="user", cascade="all, delete-orphan")
    # ai_settings = relationship("AISettings", back_populates="user", uselist=False, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', username='{self.username}')>"
    
    @property
    def full_name(self):
        """Get user's full name from profile"""
        if self.profile:
            return f"{self.profile.first_name} {self.profile.last_name}".strip()
        return self.username or self.email.split('@')[0]
    
    @property
    def is_premium(self):
        """Check if user has active premium subscription"""
        if not self.subscriptions:
            return False
        
        active_subscription = next(
            (sub for sub in self.subscriptions if sub.is_active), 
            None
        )
        return active_subscription is not None and active_subscription.plan.name != 'free'
    
    def verify_email(self):
        """Mark email as verified"""
        self.is_verified = True
        self.email_verified_at = datetime.utcnow()
        self.email_verification_token = None
    
    def update_last_login(self):
        """Update last login timestamp"""
        self.last_login = datetime.utcnow()

class UserProfile(Base):
    """Extended user profile information"""
    __tablename__ = "user_profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    
    # Personal information
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    phone_number = Column(String(20), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    
    # Business information
    company_name = Column(String(200), nullable=True)
    job_title = Column(String(100), nullable=True)
    website = Column(String(500), nullable=True)
    
    # Preferences
    language = Column(String(10), default='en')
    timezone = Column(String(50), default='UTC')
    notification_email = Column(Boolean, default=True)
    notification_whatsapp = Column(Boolean, default=True)
    
    # WhatsApp settings
    whatsapp_number = Column(String(20), nullable=True)
    whatsapp_business_name = Column(String(200), nullable=True)
    whatsapp_webhook_url = Column(String(500), nullable=True)
    
    # AI preferences
    ai_model_preference = Column(String(50), default='gpt-3.5-turbo')
    ai_response_style = Column(String(50), default='professional')  # professional, casual, friendly
    ai_language = Column(String(10), default='ar')  # Arabic by default
    
    # Usage limits and quotas
    monthly_message_limit = Column(Integer, default=100)
    monthly_messages_used = Column(Integer, default=0)
    file_storage_limit_mb = Column(Integer, default=100)  # MB
    file_storage_used_mb = Column(Integer, default=0)
    
    # Billing address
    billing_address_line1 = Column(String(255), nullable=True)
    billing_address_line2 = Column(String(255), nullable=True)
    billing_city = Column(String(100), nullable=True)
    billing_state = Column(String(100), nullable=True)
    billing_postal_code = Column(String(20), nullable=True)
    billing_country = Column(String(100), nullable=True)
    
    # Additional metadata
    bio = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)  # Internal notes
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<UserProfile(user_id={self.user_id}, name='{self.first_name} {self.last_name}')>"
    
    @property
    def full_name(self):
        """Get full name"""
        return f"{self.first_name} {self.last_name}".strip()
    
    @property
    def message_usage_percentage(self):
        """Calculate message usage percentage"""
        if self.monthly_message_limit == 0:
            return 0
        return min(100, (self.monthly_messages_used / self.monthly_message_limit) * 100)
    
    @property
    def storage_usage_percentage(self):
        """Calculate storage usage percentage"""
        if self.file_storage_limit_mb == 0:
            return 0
        return min(100, (self.file_storage_used_mb / self.file_storage_limit_mb) * 100)
    
    def reset_monthly_usage(self):
        """Reset monthly usage counters"""
        self.monthly_messages_used = 0
    
    def increment_message_usage(self, count=1):
        """Increment message usage counter"""
        self.monthly_messages_used += count
    
    def can_send_message(self):
        """Check if user can send more messages"""
        return self.monthly_messages_used < self.monthly_message_limit
    
    def can_upload_file(self, file_size_mb):
        """Check if user can upload a file of given size"""
        return (self.file_storage_used_mb + file_size_mb) <= self.file_storage_limit_mb