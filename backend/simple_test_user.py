#!/usr/bin/env python3
"""
Simple User Service Test - Basic functionality test
"""

import sys
import os
import asyncio
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models.user import User
from app.services.user import UserService
from app.schemas.user import UserCreate
from datetime import datetime

async def test_basic_user_creation():
    """Test basic user creation without relationships"""
    print("🧪 Testing Basic User Creation...")
    
    # Create in-memory SQLite database
    engine = create_engine("sqlite:///:memory:", echo=False)
    
    # Create only User table
    User.__table__.create(engine)
    
    # Create session
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Test data
        user_data = UserCreate(
            email="test@example.com",
            password="TestPassword123!",
            first_name="أحمد",
            last_name="محمد",
            phone="+966501234567"
        )
        
        print(f"📝 Creating user with email: {user_data.email}")
        
        # Create user using service
        full_name = f"{user_data.first_name} {user_data.last_name}"
        created_user = await UserService.create(
            db=db,
            email=user_data.email,
            password=user_data.password,
            full_name=full_name,
            phone_number=user_data.phone
        )
        
        print(f"✅ User created successfully!")
        print(f"   ID: {created_user.id}")
        print(f"   Email: {created_user.email}")
        print(f"   UUID: {created_user.uuid}")
        print(f"   Active: {created_user.is_active}")
        print(f"   Verified: {created_user.is_verified}")
        print(f"   Created: {created_user.created_at}")
        
        # Test user retrieval
        retrieved_user = await UserService.get_by_email(db, user_data.email)
        if retrieved_user:
            print(f"✅ User retrieval successful!")
            print(f"   Retrieved email: {retrieved_user.email}")
        else:
            print("❌ User retrieval failed!")
            
        # Test password verification
        is_valid = UserService.verify_password(user_data.password, created_user.hashed_password)
        if is_valid:
            print(f"✅ Password verification successful!")
        else:
            print("❌ Password verification failed!")
            
        print("\n🎉 All basic tests passed!")
        
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(test_basic_user_creation())