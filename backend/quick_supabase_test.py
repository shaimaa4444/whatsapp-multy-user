#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبار سريع للاتصال مع Supabase
Quick Supabase Connection Test
"""

import os
import sys
from pathlib import Path

# إضافة مسار المشروع
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine, text
from loguru import logger

def test_supabase_connection():
    """
    اختبار الاتصال مع Supabase
    """
    print("🔍 اختبار الاتصال مع Supabase...")
    
    # قراءة متغيرات البيئة
    supabase_url = os.getenv("SUPABASE_DATABASE_URL")
    
    if not supabase_url:
        print("❌ لم يتم العثور على SUPABASE_DATABASE_URL في متغيرات البيئة")
        print("💡 تأكد من إنشاء ملف .env وإضافة الرابط")
        return False
    
    try:
        # إنشاء محرك قاعدة البيانات
        engine = create_engine(
            supabase_url,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True
        )
        
        # اختبار الاتصال
        with engine.connect() as connection:
            result = connection.execute(text("SELECT version();"))
            version = result.fetchone()[0]
            print(f"✅ تم الاتصال بنجاح مع Supabase!")
            print(f"📊 إصدار PostgreSQL: {version}")
            
            # اختبار إنشاء جدول بسيط
            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS test_connection (
                    id SERIAL PRIMARY KEY,
                    message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            
            # إدراج بيانات تجريبية
            connection.execute(text("""
                INSERT INTO test_connection (message) 
                VALUES ('اختبار الاتصال مع Supabase');
            """))
            
            # قراءة البيانات
            result = connection.execute(text("""
                SELECT COUNT(*) FROM test_connection;
            """))
            count = result.fetchone()[0]
            print(f"📝 عدد السجلات في جدول الاختبار: {count}")
            
            connection.commit()
            print("🎉 تم اختبار جميع العمليات بنجاح!")
            return True
            
    except Exception as e:
        print(f"❌ خطأ في الاتصال: {str(e)}")
        print("\n🔧 نصائح لحل المشكلة:")
        print("1. تأكد من صحة رابط قاعدة البيانات")
        print("2. تأكد من أن المشروع في Supabase نشط")
        print("3. تحقق من إعدادات الشبكة والجدار الناري")
        return False

def show_env_example():
    """
    عرض مثال على متغيرات البيئة المطلوبة
    """
    print("\n📋 مثال على ملف .env:")
    print("="*50)
    print("# Supabase Database Configuration")
    print("SUPABASE_DATABASE_URL=postgresql://postgres:[password]@db.[project-ref].supabase.co:5432/postgres")
    print("SUPABASE_URL=https://[project-ref].supabase.co")
    print("SUPABASE_ANON_KEY=your-anon-key")
    print("SUPABASE_SERVICE_ROLE_KEY=your-service-role-key")
    print("="*50)

if __name__ == "__main__":
    print("🚀 اختبار سريع للاتصال مع Supabase")
    print("="*50)
    
    # تحميل متغيرات البيئة من ملف .env إذا كان موجوداً
    env_file = project_root / ".env"
    if env_file.exists():
        from dotenv import load_dotenv
        load_dotenv(env_file)
        print("✅ تم تحميل متغيرات البيئة من .env")
    else:
        print("⚠️ لم يتم العثور على ملف .env")
        show_env_example()
    
    # تشغيل الاختبار
    success = test_supabase_connection()
    
    if success:
        print("\n🎯 الخطوات التالية:")
        print("1. تشغيل الخادم: python simple_main.py")
        print("2. اختبار API: curl http://localhost:8000/api/status")
        print("3. بدء تطوير التطبيق!")
    else:
        show_env_example()
        print("\n🔗 روابط مفيدة:")
        print("- دليل Supabase: https://supabase.com/docs")
        print("- إعداد قاعدة البيانات: https://supabase.com/docs/guides/database")