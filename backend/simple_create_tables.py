#!/usr/bin/env python3
"""
Simple script to create database tables without importing app modules
"""

from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import uuid

# Create base
Base = declarative_base()

# Define minimal models
class User(Base):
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
    oauth_provider = Column(String(50), nullable=True)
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

class UserProfile(Base):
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
    ai_response_style = Column(String(50), default='professional')
    ai_language = Column(String(10), default='ar')
    
    # Usage limits and quotas
    monthly_message_limit = Column(Integer, default=100)
    monthly_messages_used = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

def create_tables():
    """Create database tables"""
    try:
        # Database URL
        DATABASE_URL = "sqlite:///./app.db"
        
        # Create engine
        engine = create_engine(DATABASE_URL)
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        print("✅ Database tables created successfully")
        
        # Verify tables were created
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"📋 Created tables: {tables}")
        
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        raise

if __name__ == "__main__":
    create_tables()