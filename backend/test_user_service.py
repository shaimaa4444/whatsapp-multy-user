#!/usr/bin/env python3
"""
Test script for UserService
"""

import asyncio
import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.services.user import UserService
from app.schemas.user import UserCreate

async def test_user_creation():
    """Test user creation"""
    try:
        # Create async engine
        engine = create_async_engine("sqlite+aiosqlite:///./app.db")
        
        # Create session
        async_session = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
        
        async with async_session() as session:
            # Create user data
            user_data = UserCreate(
        email="test3@example.com",
        password="TestPassword123",
        confirm_password="TestPassword123",
        first_name="Test",
        last_name="User",
        phone="+1234567890"
    )
            
            # Combine first and last name for the service call
            full_name = f"{user_data.first_name} {user_data.last_name}"
            
            # Create user
            user = await UserService.create(
                db=session,
                email=user_data.email,
                password=user_data.password,
                full_name=full_name,
                phone_number=user_data.phone
            )
            
            print(f"✅ User created successfully: {user.email}")
            print(f"📋 User ID: {user.id}")
            
    except Exception as e:
        print(f"❌ Error creating user: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_user_creation())