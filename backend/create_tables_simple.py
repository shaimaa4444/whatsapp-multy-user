#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سكريبت بسيط لإنشاء الجداول في قاعدة البيانات
Simple script to create database tables
"""

import os
import sys
from pathlib import Path
from sqlalchemy import create_engine, text, Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Float, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from loguru import logger

# إضافة مسار المشروع
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# تحميل متغيرات البيئة
try:
    from dotenv import load_dotenv
    env_file = project_root / ".env"
    if env_file.exists():
        load_dotenv(env_file)
        logger.info("✅ تم تحميل متغيرات البيئة من .env")
except ImportError:
    logger.warning("⚠️ مكتبة python-dotenv غير مثبتة")

# إنشاء Base للنماذج
Base = declarative_base()

# تعريف النماذج الأساسية
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_superuser = Column(Boolean, default=False)
    phone_number = Column(String(20), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    
    # العلاقات
    subscriptions = relationship("Subscription", back_populates="user")
    messages = relationship("Message", back_populates="user")
    whatsapp_accounts = relationship("WhatsAppAccount", back_populates="user")

class Subscription(Base):
    __tablename__ = "subscriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_name = Column(String(100), nullable=False)
    status = Column(String(50), default="active")  # active, cancelled, expired
    stripe_subscription_id = Column(String(255), nullable=True)
    stripe_customer_id = Column(String(255), nullable=True)
    current_period_start = Column(DateTime, nullable=True)
    current_period_end = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # الحدود
    messages_limit = Column(Integer, default=1000)
    messages_used = Column(Integer, default=0)
    ai_requests_limit = Column(Integer, default=100)
    ai_requests_used = Column(Integer, default=0)
    
    # العلاقات
    user = relationship("User", back_populates="subscriptions")

class WhatsAppAccount(Base):
    __tablename__ = "whatsapp_accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    phone_number = Column(String(20), unique=True, nullable=False)
    display_name = Column(String(255), nullable=True)
    is_connected = Column(Boolean, default=False)
    qr_code = Column(Text, nullable=True)
    session_data = Column(JSON, nullable=True)
    webhook_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_activity = Column(DateTime, nullable=True)
    
    # العلاقات
    user = relationship("User", back_populates="whatsapp_accounts")
    messages = relationship("Message", back_populates="whatsapp_account")

class Message(Base):
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    whatsapp_account_id = Column(Integer, ForeignKey("whatsapp_accounts.id"), nullable=False)
    
    # بيانات الرسالة
    message_id = Column(String(255), unique=True, nullable=False)
    from_number = Column(String(20), nullable=False)
    to_number = Column(String(20), nullable=False)
    message_type = Column(String(50), default="text")  # text, image, audio, video, document
    content = Column(Text, nullable=True)
    media_url = Column(String(500), nullable=True)
    
    # حالة الرسالة
    status = Column(String(50), default="pending")  # pending, sent, delivered, read, failed
    direction = Column(String(20), nullable=False)  # inbound, outbound
    
    # الذكاء الاصطناعي
    ai_processed = Column(Boolean, default=False)
    ai_response = Column(Text, nullable=True)
    ai_confidence = Column(Float, nullable=True)
    
    # التوقيتات
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    read_at = Column(DateTime, nullable=True)
    
    # العلاقات
    user = relationship("User", back_populates="messages")
    whatsapp_account = relationship("WhatsAppAccount", back_populates="messages")

class AIModel(Base):
    __tablename__ = "ai_models"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    provider = Column(String(50), nullable=False)  # openai, anthropic, google
    model_id = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    
    # إعدادات النموذج
    max_tokens = Column(Integer, default=1000)
    temperature = Column(Float, default=0.7)
    top_p = Column(Float, default=1.0)
    
    # التسعير
    cost_per_1k_tokens = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class APIKey(Base):
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    key_hash = Column(String(255), nullable=False)
    key_prefix = Column(String(20), nullable=False)
    is_active = Column(Boolean, default=True)
    
    # الصلاحيات
    permissions = Column(JSON, nullable=True)
    
    # الاستخدام
    last_used = Column(DateTime, nullable=True)
    usage_count = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)

def get_database_url():
    """
    الحصول على رابط قاعدة البيانات
    """
    # أولوية للـ Supabase
    supabase_url = os.getenv("SUPABASE_DATABASE_URL")
    if supabase_url:
        logger.info("🚀 استخدام Supabase Database")
        return supabase_url
    
    # ثم DATABASE_URL العادي
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        logger.info("🐘 استخدام PostgreSQL Database")
        return database_url
    
    # افتراضي SQLite للتطوير
    sqlite_url = "sqlite:///./saas_ai_whatsapp.db"
    logger.info("🗄️ استخدام SQLite Database للتطوير")
    return sqlite_url

def create_tables():
    """
    إنشاء جميع الجداول
    """
    print("🔧 بدء إنشاء الجداول...")
    
    try:
        # الحصول على رابط قاعدة البيانات
        database_url = get_database_url()
        print(f"📊 رابط قاعدة البيانات: {database_url[:50]}...")
        
        # إنشاء محرك قاعدة البيانات
        if database_url.startswith("sqlite"):
            engine = create_engine(
                database_url,
                connect_args={"check_same_thread": False},
                echo=True
            )
        else:
            engine = create_engine(
                database_url,
                echo=True,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True
            )
        
        # اختبار الاتصال
        with engine.connect() as connection:
            if database_url.startswith("postgresql"):
                result = connection.execute(text("SELECT version();"))
                version = result.fetchone()[0]
                print(f"✅ متصل بـ PostgreSQL: {version[:100]}...")
            else:
                result = connection.execute(text("SELECT sqlite_version();"))
                version = result.fetchone()[0]
                print(f"✅ متصل بـ SQLite: {version}")
        
        # إنشاء الجداول
        print("📋 إنشاء الجداول...")
        Base.metadata.create_all(bind=engine)
        
        # التحقق من الجداول المُنشأة
        with engine.connect() as connection:
            if database_url.startswith("postgresql"):
                result = connection.execute(text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name;
                """))
            else:
                result = connection.execute(text("""
                    SELECT name FROM sqlite_master 
                    WHERE type='table' 
                    ORDER BY name;
                """))
            
            tables = [row[0] for row in result.fetchall()]
            print(f"\n📊 الجداول المُنشأة ({len(tables)}):")
            for table in tables:
                print(f"  ✓ {table}")
        
        print("\n🎉 تم إنشاء جميع الجداول بنجاح!")
        return True
        
    except Exception as e:
        print(f"❌ خطأ في إنشاء الجداول: {str(e)}")
        logger.error(f"Database creation error: {e}")
        return False

if __name__ == "__main__":
    print("🚀 سكريبت إنشاء الجداول")
    print("="*50)
    
    success = create_tables()
    
    if success:
        print("\n🎯 الخطوات التالية:")
        print("1. تشغيل الخادم: python simple_main.py")
        print("2. اختبار API: curl http://localhost:8000/api/status")
        print("3. بدء استخدام التطبيق!")
    else:
        print("\n🔧 نصائح لحل المشاكل:")
        print("1. تأكد من صحة رابط قاعدة البيانات في .env")
        print("2. تأكد من تشغيل خادم قاعدة البيانات")
        print("3. تحقق من صلاحيات الاتصال")