#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبار الاتصال مع قاعدة البيانات والتحقق من الجداول
Test database connection and verify tables
"""

import os
import sys
from pathlib import Path
from sqlalchemy import create_engine, text, inspect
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

def get_database_url():
    """
    الحصول على رابط قاعدة البيانات
    """
    # أولوية للـ Supabase
    supabase_url = os.getenv("SUPABASE_DATABASE_URL")
    if supabase_url:
        return supabase_url, "Supabase"
    
    # ثم DATABASE_URL العادي
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        if "postgresql" in database_url:
            return database_url, "PostgreSQL"
        elif "sqlite" in database_url:
            return database_url, "SQLite"
    
    return None, "Unknown"

def test_database_connection():
    """
    اختبار الاتصال مع قاعدة البيانات
    """
    print("🔍 اختبار الاتصال مع قاعدة البيانات...")
    
    try:
        # الحصول على رابط قاعدة البيانات
        database_url, db_type = get_database_url()
        
        if not database_url:
            print("❌ لم يتم العثور على رابط قاعدة البيانات")
            return False
        
        print(f"📊 نوع قاعدة البيانات: {db_type}")
        print(f"🔗 الرابط: {database_url[:50]}...")
        
        # إنشاء محرك قاعدة البيانات
        if database_url.startswith("sqlite"):
            engine = create_engine(
                database_url,
                connect_args={"check_same_thread": False}
            )
        else:
            engine = create_engine(
                database_url,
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
        
        # فحص الجداول
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        print(f"\n📋 الجداول الموجودة ({len(tables)}):")
        if tables:
            for table in sorted(tables):
                print(f"  ✓ {table}")
                
                # عرض عدد السجلات في كل جدول
                try:
                    with engine.connect() as connection:
                        result = connection.execute(text(f"SELECT COUNT(*) FROM {table};"))
                        count = result.fetchone()[0]
                        print(f"    📊 عدد السجلات: {count}")
                except Exception as e:
                    print(f"    ⚠️ خطأ في قراءة الجدول: {str(e)[:50]}...")
        else:
            print("  ⚠️ لا توجد جداول")
        
        # اختبار إدراج بيانات تجريبية
        print("\n🧪 اختبار إدراج بيانات تجريبية...")
        try:
            with engine.connect() as connection:
                # إنشاء جدول اختبار
                connection.execute(text("""
                    CREATE TABLE IF NOT EXISTS test_table (
                        id INTEGER PRIMARY KEY,
                        message TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """))
                
                # إدراج بيانات
                connection.execute(text("""
                    INSERT INTO test_table (message) 
                    VALUES ('اختبار قاعدة البيانات');
                """))
                
                # قراءة البيانات
                result = connection.execute(text("""
                    SELECT COUNT(*) FROM test_table;
                """))
                count = result.fetchone()[0]
                print(f"✅ تم إدراج البيانات بنجاح. العدد الإجمالي: {count}")
                
                # حذف الجدول التجريبي
                connection.execute(text("DROP TABLE test_table;"))
                print("🗑️ تم حذف الجدول التجريبي")
                
                connection.commit()
                
        except Exception as e:
            print(f"❌ خطأ في اختبار البيانات: {str(e)}")
        
        print("\n🎉 اختبار قاعدة البيانات مكتمل!")
        return True
        
    except Exception as e:
        print(f"❌ خطأ في الاتصال: {str(e)}")
        return False

def check_required_tables():
    """
    التحقق من وجود الجداول المطلوبة
    """
    required_tables = [
        'users', 'subscriptions', 'whatsapp_accounts', 
        'messages', 'ai_models', 'api_keys'
    ]
    
    print("\n🔍 التحقق من الجداول المطلوبة...")
    
    try:
        database_url, _ = get_database_url()
        if not database_url:
            print("❌ لا يمكن الاتصال بقاعدة البيانات")
            return False
        
        engine = create_engine(database_url)
        inspector = inspect(engine)
        existing_tables = inspector.get_table_names()
        
        missing_tables = []
        for table in required_tables:
            if table in existing_tables:
                print(f"  ✅ {table}")
            else:
                print(f"  ❌ {table} (مفقود)")
                missing_tables.append(table)
        
        if missing_tables:
            print(f"\n⚠️ الجداول المفقودة ({len(missing_tables)}):")
            for table in missing_tables:
                print(f"  - {table}")
            print("\n💡 تشغيل: python create_tables_simple.py")
            return False
        else:
            print("\n✅ جميع الجداول المطلوبة موجودة!")
            return True
            
    except Exception as e:
        print(f"❌ خطأ في فحص الجداول: {str(e)}")
        return False

if __name__ == "__main__":
    print("🚀 اختبار قاعدة البيانات")
    print("="*50)
    
    # اختبار الاتصال
    connection_ok = test_database_connection()
    
    if connection_ok:
        # التحقق من الجداول المطلوبة
        tables_ok = check_required_tables()
        
        if tables_ok:
            print("\n🎯 قاعدة البيانات جاهزة للاستخدام!")
            print("\n📋 الخطوات التالية:")
            print("1. إعادة تشغيل الخادم لتحديث حالة قاعدة البيانات")
            print("2. اختبار API endpoints")
            print("3. بدء تطوير الميزات")
        else:
            print("\n🔧 يجب إنشاء الجداول المفقودة أولاً")
    else:
        print("\n🔧 يجب إصلاح مشكلة الاتصال أولاً")
        print("\n💡 نصائح:")
        print("1. تحقق من ملف .env")
        print("2. تأكد من تشغيل خادم قاعدة البيانات")
        print("3. تحقق من صلاحيات الاتصال")