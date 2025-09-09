#!/usr/bin/env python3
"""
Supabase Database Setup for SaaS AI WhatsApp
هذا الملف يحتوي على إعداد قاعدة البيانات باستخدام Supabase
"""

import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.models import Base
from app.core.config import get_settings
from loguru import logger

def create_supabase_connection_string(
    host: str,
    database: str,
    user: str,
    password: str,
    port: int = 5432
) -> str:
    """
    إنشاء connection string لـ Supabase PostgreSQL
    """
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"

def test_supabase_connection(connection_string: str) -> bool:
    """
    اختبار الاتصال بقاعدة البيانات
    """
    try:
        engine = create_engine(connection_string)
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            logger.info("✅ تم الاتصال بقاعدة البيانات بنجاح")
            return True
    except Exception as e:
        logger.error(f"❌ فشل الاتصال بقاعدة البيانات: {e}")
        return False

def create_tables_supabase(connection_string: str):
    """
    إنشاء الجداول في Supabase
    """
    try:
        engine = create_engine(connection_string)
        
        # إنشاء الجداول
        Base.metadata.create_all(bind=engine)
        logger.info("✅ تم إنشاء جميع الجداول بنجاح")
        
        # عرض الجداول المنشأة
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
            """))
            tables = [row[0] for row in result]
            logger.info(f"الجداول المنشأة: {', '.join(tables)}")
            
    except Exception as e:
        logger.error(f"❌ خطأ في إنشاء الجداول: {e}")
        raise

def setup_supabase_database():
    """
    إعداد قاعدة البيانات الكامل
    """
    logger.info("🚀 بدء إعداد قاعدة البيانات Supabase...")
    
    # قراءة متغيرات البيئة
    supabase_url = os.getenv("SUPABASE_DATABASE_URL")
    
    if not supabase_url:
        logger.error("❌ متغير SUPABASE_DATABASE_URL غير موجود")
        logger.info("يرجى إضافة المتغيرات التالية إلى ملف .env:")
        logger.info("SUPABASE_DATABASE_URL=postgresql://postgres:[password]@[host]:5432/postgres")
        return False
    
    # اختبار الاتصال
    if not test_supabase_connection(supabase_url):
        return False
    
    # إنشاء الجداول
    create_tables_supabase(supabase_url)
    
    logger.info("✅ تم إعداد قاعدة البيانات بنجاح!")
    return True

if __name__ == "__main__":
    setup_supabase_database()