#!/usr/bin/env python3
"""
اختبار اتصال Supabase
ملف لاختبار الاتصال بقاعدة بيانات Supabase
"""

import os
import sys
from pathlib import Path

# إضافة مسار المشروع
sys.path.append(str(Path(__file__).parent))

from sqlalchemy import create_engine, text
from loguru import logger
from decouple import config

def test_database_connection():
    """
    اختبار الاتصال بقاعدة البيانات
    """
    logger.info("🔍 بدء اختبار اتصال قاعدة البيانات...")
    
    # قراءة رابط قاعدة البيانات
    database_url = config("SUPABASE_DATABASE_URL", default=None)
    if not database_url:
        database_url = config("DATABASE_URL", default=None)
    
    if not database_url:
        logger.error("❌ لم يتم العثور على رابط قاعدة البيانات")
        logger.info("يرجى إضافة SUPABASE_DATABASE_URL أو DATABASE_URL إلى ملف .env")
        return False
    
    try:
        # إنشاء محرك قاعدة البيانات
        engine = create_engine(database_url)
        
        # اختبار الاتصال
        with engine.connect() as connection:
            result = connection.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            logger.info(f"✅ تم الاتصال بنجاح! إصدار PostgreSQL: {version}")
            
            # اختبار إنشاء جدول تجريبي
            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS test_connection (
                    id SERIAL PRIMARY KEY,
                    message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))
            
            # إدراج بيانات تجريبية
            connection.execute(text("""
                INSERT INTO test_connection (message) 
                VALUES ('اختبار الاتصال بنجاح!')
            """))
            
            # قراءة البيانات
            result = connection.execute(text("""
                SELECT message, created_at FROM test_connection 
                ORDER BY created_at DESC LIMIT 1
            """))
            
            row = result.fetchone()
            if row:
                logger.info(f"✅ تم إدراج وقراءة البيانات: {row[0]}")
            
            # حذف الجدول التجريبي
            connection.execute(text("DROP TABLE IF EXISTS test_connection"))
            logger.info("✅ تم حذف الجدول التجريبي")
            
            connection.commit()
            
        return True
        
    except Exception as e:
        logger.error(f"❌ فشل الاتصال بقاعدة البيانات: {e}")
        return False

def test_supabase_api():
    """
    اختبار Supabase API
    """
    logger.info("🔍 بدء اختبار Supabase API...")
    
    try:
        from supabase import create_client
        
        supabase_url = config("SUPABASE_URL", default=None)
        supabase_key = config("SUPABASE_ANON_KEY", default=None)
        
        if not supabase_url or not supabase_key:
            logger.warning("⚠️ متغيرات Supabase API غير موجودة")
            logger.info("يرجى إضافة SUPABASE_URL و SUPABASE_ANON_KEY إلى ملف .env")
            return False
        
        # إنشاء عميل Supabase
        supabase = create_client(supabase_url, supabase_key)
        
        # اختبار API بسيط
        response = supabase.table('users').select('id').limit(1).execute()
        logger.info("✅ Supabase API يعمل بنجاح!")
        
        return True
        
    except ImportError:
        logger.warning("⚠️ مكتبة supabase غير مثبتة")
        logger.info("قم بتثبيتها: pip install supabase")
        return False
    except Exception as e:
        logger.error(f"❌ فشل اختبار Supabase API: {e}")
        return False

def check_environment_variables():
    """
    فحص متغيرات البيئة المطلوبة
    """
    logger.info("🔍 فحص متغيرات البيئة...")
    
    required_vars = [
        "SUPABASE_DATABASE_URL",
        "SUPABASE_URL", 
        "SUPABASE_ANON_KEY"
    ]
    
    optional_vars = [
        "SUPABASE_SERVICE_ROLE_KEY",
        "DATABASE_URL",
        "ASYNC_DATABASE_URL"
    ]
    
    missing_required = []
    missing_optional = []
    
    for var in required_vars:
        if not config(var, default=None):
            missing_required.append(var)
        else:
            logger.info(f"✅ {var}: موجود")
    
    for var in optional_vars:
        if not config(var, default=None):
            missing_optional.append(var)
        else:
            logger.info(f"✅ {var}: موجود")
    
    if missing_required:
        logger.error(f"❌ متغيرات مطلوبة مفقودة: {', '.join(missing_required)}")
        return False
    
    if missing_optional:
        logger.warning(f"⚠️ متغيرات اختيارية مفقودة: {', '.join(missing_optional)}")
    
    return True

def main():
    """
    الدالة الرئيسية للاختبار
    """
    logger.info("🚀 بدء اختبار إعداد Supabase...")
    
    # فحص متغيرات البيئة
    if not check_environment_variables():
        logger.error("❌ يرجى إعداد متغيرات البيئة المطلوبة أولاً")
        logger.info("راجع ملف SUPABASE_SETUP_GUIDE.md للتفاصيل")
        return
    
    # اختبار قاعدة البيانات
    db_success = test_database_connection()
    
    # اختبار API
    api_success = test_supabase_api()
    
    # النتيجة النهائية
    logger.info("\n" + "="*50)
    if db_success and api_success:
        logger.info("🎉 جميع الاختبارات نجحت! Supabase جاهز للاستخدام")
        logger.info("يمكنك الآن تشغيل الخادم: python -m uvicorn app.main:app --reload")
    elif db_success:
        logger.info("✅ قاعدة البيانات تعمل، لكن API يحتاج إعداد")
    elif api_success:
        logger.info("✅ API يعمل، لكن قاعدة البيانات تحتاج إعداد")
    else:
        logger.error("❌ فشل في جميع الاختبارات")
        logger.info("راجع ملف SUPABASE_SETUP_GUIDE.md لحل المشاكل")
    logger.info("="*50)

if __name__ == "__main__":
    main()