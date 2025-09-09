#!/usr/bin/env python3
"""
Supabase Client Integration
عميل Supabase للتكامل مع قاعدة البيانات والخدمات
"""

import os
from typing import Optional, Dict, Any, List
from supabase import create_client, Client
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from loguru import logger
from app.core.config import get_settings

class SupabaseManager:
    """
    مدير Supabase للتعامل مع قاعدة البيانات والخدمات
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.supabase_client: Optional[Client] = None
        self.database_engine = None
        self.session_maker = None
        self._initialize_clients()
    
    def _initialize_clients(self):
        """
        تهيئة عملاء Supabase
        """
        try:
            # تهيئة Supabase Client
            supabase_url = os.getenv("SUPABASE_URL")
            supabase_key = os.getenv("SUPABASE_ANON_KEY")
            
            if supabase_url and supabase_key:
                self.supabase_client = create_client(supabase_url, supabase_key)
                logger.info("✅ تم تهيئة Supabase Client بنجاح")
            else:
                logger.warning("⚠️ متغيرات Supabase غير موجودة")
            
            # تهيئة Database Engine
            database_url = os.getenv("SUPABASE_DATABASE_URL") or self.settings.DATABASE_URL
            if database_url and database_url.startswith("postgresql"):
                self.database_engine = create_engine(
                    database_url,
                    pool_size=self.settings.DATABASE_POOL_SIZE,
                    max_overflow=self.settings.DATABASE_MAX_OVERFLOW,
                    pool_pre_ping=True,
                    pool_recycle=self.settings.DATABASE_POOL_RECYCLE,
                    echo=self.settings.DATABASE_ECHO
                )
                self.session_maker = sessionmaker(
                    autocommit=False, 
                    autoflush=False, 
                    bind=self.database_engine
                )
                logger.info("✅ تم تهيئة Database Engine بنجاح")
            
        except Exception as e:
            logger.error(f"❌ خطأ في تهيئة Supabase: {e}")
    
    def test_connection(self) -> bool:
        """
        اختبار الاتصال بـ Supabase
        """
        try:
            if self.supabase_client:
                # اختبار API
                response = self.supabase_client.table('users').select('id').limit(1).execute()
                logger.info("✅ اتصال Supabase API يعمل")
            
            if self.database_engine:
                # اختبار قاعدة البيانات
                with self.database_engine.connect() as conn:
                    conn.execute("SELECT 1")
                logger.info("✅ اتصال قاعدة البيانات يعمل")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ فشل اختبار الاتصال: {e}")
            return False
    
    def get_database_session(self):
        """
        الحصول على جلسة قاعدة البيانات
        """
        if self.session_maker:
            return self.session_maker()
        else:
            raise Exception("Database session maker not initialized")
    
    # ==========================================
    # User Management Operations
    # ==========================================
    
    def create_user(self, email: str, password: str, user_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        إنشاء مستخدم جديد
        """
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            # إنشاء المستخدم في Auth
            auth_response = self.supabase_client.auth.sign_up({
                "email": email,
                "password": password
            })
            
            if auth_response.user:
                # إضافة بيانات إضافية في جدول المستخدمين
                if user_data:
                    user_data['id'] = auth_response.user.id
                    user_data['email'] = email
                    
                    self.supabase_client.table('users').insert(user_data).execute()
                
                logger.info(f"✅ تم إنشاء المستخدم: {email}")
                return {
                    "success": True,
                    "user": auth_response.user,
                    "session": auth_response.session
                }
            
        except Exception as e:
            logger.error(f"❌ خطأ في إنشاء المستخدم: {e}")
            return {"success": False, "error": str(e)}
    
    def authenticate_user(self, email: str, password: str) -> Dict[str, Any]:
        """
        مصادقة المستخدم
        """
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            response = self.supabase_client.auth.sign_in_with_password({
                "email": email,
                "password": password
            })
            
            if response.user:
                logger.info(f"✅ تم تسجيل دخول المستخدم: {email}")
                return {
                    "success": True,
                    "user": response.user,
                    "session": response.session
                }
            
        except Exception as e:
            logger.error(f"❌ خطأ في المصادقة: {e}")
            return {"success": False, "error": str(e)}
    
    def get_user_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        الحصول على ملف المستخدم
        """
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            response = self.supabase_client.table('users').select('*').eq('id', user_id).execute()
            
            if response.data:
                return response.data[0]
            
        except Exception as e:
            logger.error(f"❌ خطأ في جلب ملف المستخدم: {e}")
        
        return None
    
    # ==========================================
    # Data Operations
    # ==========================================
    
    def insert_data(self, table_name: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        إدراج بيانات في جدول
        """
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            response = self.supabase_client.table(table_name).insert(data).execute()
            
            logger.info(f"✅ تم إدراج البيانات في {table_name}")
            return {"success": True, "data": response.data}
            
        except Exception as e:
            logger.error(f"❌ خطأ في إدراج البيانات: {e}")
            return {"success": False, "error": str(e)}
    
    def select_data(self, table_name: str, filters: Dict[str, Any] = None, 
                   columns: str = "*", limit: int = None) -> List[Dict[str, Any]]:
        """
        استعلام البيانات من جدول
        """
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            query = self.supabase_client.table(table_name).select(columns)
            
            # إضافة الفلاتر
            if filters:
                for key, value in filters.items():
                    query = query.eq(key, value)
            
            # إضافة الحد الأقصى
            if limit:
                query = query.limit(limit)
            
            response = query.execute()
            return response.data
            
        except Exception as e:
            logger.error(f"❌ خطأ في استعلام البيانات: {e}")
            return []
    
    def update_data(self, table_name: str, data: Dict[str, Any], 
                   filters: Dict[str, Any]) -> Dict[str, Any]:
        """
        تحديث البيانات في جدول
        """
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            query = self.supabase_client.table(table_name).update(data)
            
            # إضافة الفلاتر
            for key, value in filters.items():
                query = query.eq(key, value)
            
            response = query.execute()
            
            logger.info(f"✅ تم تحديث البيانات في {table_name}")
            return {"success": True, "data": response.data}
            
        except Exception as e:
            logger.error(f"❌ خطأ في تحديث البيانات: {e}")
            return {"success": False, "error": str(e)}
    
    def delete_data(self, table_name: str, filters: Dict[str, Any]) -> Dict[str, Any]:
        """
        حذف البيانات من جدول
        """
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            query = self.supabase_client.table(table_name)
            
            # إضافة الفلاتر
            for key, value in filters.items():
                query = query.eq(key, value)
            
            response = query.delete().execute()
            
            logger.info(f"✅ تم حذف البيانات من {table_name}")
            return {"success": True, "data": response.data}
            
        except Exception as e:
            logger.error(f"❌ خطأ في حذف البيانات: {e}")
            return {"success": False, "error": str(e)}
    
    # ==========================================
    # File Storage Operations
    # ==========================================
    
    def upload_file(self, bucket_name: str, file_path: str, file_data: bytes) -> Dict[str, Any]:
        """
        رفع ملف إلى Supabase Storage
        """
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            response = self.supabase_client.storage.from_(bucket_name).upload(
                file_path, file_data
            )
            
            logger.info(f"✅ تم رفع الملف: {file_path}")
            return {"success": True, "path": response.path}
            
        except Exception as e:
            logger.error(f"❌ خطأ في رفع الملف: {e}")
            return {"success": False, "error": str(e)}
    
    def get_file_url(self, bucket_name: str, file_path: str) -> Optional[str]:
        """
        الحصول على رابط الملف
        """
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            response = self.supabase_client.storage.from_(bucket_name).get_public_url(file_path)
            return response
            
        except Exception as e:
            logger.error(f"❌ خطأ في الحصول على رابط الملف: {e}")
            return None

# إنشاء مثيل عام
supabase_manager = SupabaseManager()

# دوال مساعدة
def get_supabase_client() -> SupabaseManager:
    """الحصول على عميل Supabase"""
    return supabase_manager

def test_supabase_connection() -> bool:
    """اختبار اتصال Supabase"""
    return supabase_manager.test_connection()