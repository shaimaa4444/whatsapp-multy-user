#!/usr/bin/env python3
"""
Script to create database tables manually
"""

import asyncio
import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import Base, DatabaseManager
from app.core.config import settings

# Import models in correct order to avoid foreign key issues
from app.models.user import User, UserProfile
from app.models.subscription import Subscription, SubscriptionPlan
from app.models.whatsapp import WhatsAppConnection, ConnectionStatus
from app.models.conversation import Conversation
from app.models.message import Message, MessageType, MessageDirection, MessageStatus, MessageSender
from app.models.file_upload import FileUpload
from app.models.knowledge_base import KnowledgeBase, KnowledgeDocument, DocumentChunk
from app.models.billing import PaymentMethod, Invoice, InvoiceItem, Payment, UsageRecord
from app.models.settings import SystemSetting, UserSetting, WhatsAppConfig, AIConfig

async def create_tables():
    """Create all database tables"""
    db_manager = DatabaseManager()
    
    try:
        # Connect to database
        await db_manager.connect()
        print("✅ Connected to database")
        
        # Create tables in specific order to handle foreign keys
        tables_to_create = [
            User.__table__,
            UserProfile.__table__,
            SubscriptionPlan.__table__,
            Subscription.__table__,
            WhatsAppConnection.__table__,
            Conversation.__table__,
            Message.__table__,
            FileUpload.__table__,
            KnowledgeBase.__table__,
            KnowledgeDocument.__table__,
            DocumentChunk.__table__,
            PaymentMethod.__table__,
            Invoice.__table__,
            InvoiceItem.__table__,
            Payment.__table__,
            UsageRecord.__table__,
            SystemSetting.__table__,
            UserSetting.__table__,
            WhatsAppConfig.__table__,
            AIConfig.__table__,
        ]
        
        async with db_manager.async_engine.begin() as conn:
            for table in tables_to_create:
                try:
                    await conn.run_sync(table.create, checkfirst=True)
                    print(f"✅ Created table: {table.name}")
                except Exception as e:
                    print(f"⚠️  Table {table.name} already exists or error: {e}")
        
        print("\n✅ All tables processed successfully")
        
        # List created tables
        from sqlalchemy import text
        async with db_manager.async_engine.begin() as conn:
            result = await conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table';")
            )
            tables = result.fetchall()
            print("\n📋 Database tables:")
            for table in tables:
                print(f"  - {table[0]}")
                
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        raise
    finally:
        await db_manager.disconnect()
        print("\n👋 Database connection closed")

if __name__ == "__main__":
    print("🚀 Creating database tables...")
    print(f"📁 Database URL: {settings.ASYNC_DATABASE_URL}")
    asyncio.run(create_tables())