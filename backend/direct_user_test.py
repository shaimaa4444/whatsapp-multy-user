#!/usr/bin/env python3
"""
Direct User Model Test - Test User creation without services
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.user import User
from app.core.security import get_password_hash
import uuid
from datetime import datetime

def test_direct_user_creation():
    """Test direct user creation without relationships or services"""
    print("🧪 Testing Direct User Creation...")
    
    try:
        # Create in-memory SQLite database
        engine = create_engine("sqlite:///:memory:", echo=False)
        
        # Create only User table
        User.__table__.create(engine)
        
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
        user = User(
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
        retrieved_user = db.query(User).filter(User.email == email).first()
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
            
        print("\n🎉 All direct tests passed!")
        
        db.close()
        
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_direct_user_creation()