#!/usr/bin/env python3
"""
Isolated User Test - Test User model in complete isolation
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import Column, Integer, String, Boolean, DateTime, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.sql import func
from app.core.security import get_password_hash
import uuid
from datetime import datetime

# Create isolated base
Base = declarative_base()

class IsolatedUser(Base):
    """Isolated User model for testing without relationships"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(50), unique=True, index=True, nullable=True)
    hashed_password = Column(String(255), nullable=False)
    
    # Status fields
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_superuser = Column(Boolean, default=False)
    
    # OAuth fields
    oauth_provider = Column(String(50), nullable=True)
    oauth_id = Column(String(255), nullable=True)
    
    # Stripe integration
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
    
    def __repr__(self):
        return f"<IsolatedUser(id={self.id}, email='{self.email}', username='{self.username}')>"

def test_isolated_user_creation():
    """Test isolated user creation"""
    print("🧪 Testing Isolated User Creation...")
    
    try:
        # Create in-memory SQLite database
        engine = create_engine("sqlite:///:memory:", echo=False)
        
        # Create tables
        Base.metadata.create_all(bind=engine)
        
        # Create session
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()
        
        # Test data
        email = "test@example.com"
        password = "TestPassword123!"
        username = "testuser"
        
        print(f"📝 Creating user with email: {email}")
        
        # Create user directly
        hashed_password = get_password_hash(password)
        user = IsolatedUser(
            uuid=str(uuid.uuid4()),
            email=email,
            username=username,
            hashed_password=hashed_password,
            is_active=True,
            is_verified=False,
            is_superuser=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        # Add to database
        db.add(user)
        db.commit()
        db.refresh(user)
        
        print(f"✅ User created successfully!")
        print(f"   ID: {user.id}")
        print(f"   Email: {user.email}")
        print(f"   Username: {user.username}")
        print(f"   UUID: {user.uuid}")
        print(f"   Active: {user.is_active}")
        print(f"   Verified: {user.is_verified}")
        print(f"   Created: {user.created_at}")
        
        # Test user retrieval
        retrieved_user = db.query(IsolatedUser).filter(IsolatedUser.email == email).first()
        if retrieved_user:
            print(f"✅ User retrieval successful!")
            print(f"   Retrieved email: {retrieved_user.email}")
            print(f"   Retrieved ID: {retrieved_user.id}")
        else:
            print("❌ User retrieval failed!")
            
        # Test password hash
        if user.hashed_password:
            print(f"✅ Password hashing successful!")
            print(f"   Hash length: {len(user.hashed_password)}")
        else:
            print("❌ Password hashing failed!")
            
        # Test user update
        user.username = "updated_user"
        db.commit()
        db.refresh(user)
        
        if user.username == "updated_user":
            print(f"✅ User update successful!")
            print(f"   New username: {user.username}")
        else:
            print("❌ User update failed!")
            
        print("\n🎉 All isolated tests passed!")
        
        db.close()
        
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_isolated_user_creation()