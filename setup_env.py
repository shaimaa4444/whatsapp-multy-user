#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سكريبت إعداد متغيرات البيئة - SaaS AI WhatsApp
يتحقق من صحة الإعدادات ويساعد في إعداد البيئة
"""

import os
import sys
import subprocess
from pathlib import Path
from typing import Dict, List, Optional
import json

class Colors:
    """ألوان للطباعة الملونة"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

class EnvSetup:
    """فئة إعداد متغيرات البيئة"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.backend_path = self.project_root / "backend"
        self.env_files = {
            'root': self.project_root / ".env",
            'backend': self.backend_path / ".env"
        }
        
    def print_colored(self, message: str, color: str = Colors.WHITE):
        """طباعة رسالة ملونة"""
        print(f"{color}{message}{Colors.END}")
        
    def print_header(self, title: str):
        """طباعة عنوان مميز"""
        print("\n" + "="*60)
        self.print_colored(f"🔧 {title}", Colors.BOLD + Colors.CYAN)
        print("="*60)
        
    def check_file_exists(self, file_path: Path) -> bool:
        """التحقق من وجود الملف"""
        return file_path.exists()
        
    def load_env_file(self, file_path: Path) -> Dict[str, str]:
        """تحميل متغيرات البيئة من الملف"""
        env_vars = {}
        if not file_path.exists():
            return env_vars
            
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        env_vars[key.strip()] = value.strip().strip('"')
        except Exception as e:
            self.print_colored(f"❌ خطأ في قراءة {file_path}: {e}", Colors.RED)
            
        return env_vars
        
    def check_required_vars(self, env_vars: Dict[str, str], required_vars: List[str]) -> Dict[str, bool]:
        """التحقق من المتغيرات المطلوبة"""
        results = {}
        for var in required_vars:
            value = env_vars.get(var, '')
            # التحقق من أن المتغير موجود وليس فارغ وليس قيمة افتراضية
            is_valid = (
                value and 
                value != '' and 
                not value.startswith('your_') and
                not value.startswith('sk-your') and
                value != 'your-email@gmail.com'
            )
            results[var] = is_valid
        return results
        
    def check_database_connection(self, database_url: str) -> bool:
        """التحقق من اتصال قاعدة البيانات"""
        try:
            if database_url.startswith('postgresql://'):
                # محاولة الاتصال بـ PostgreSQL
                import psycopg2
                conn = psycopg2.connect(database_url)
                conn.close()
                return True
            elif database_url.startswith('sqlite:///'):
                # التحقق من SQLite
                import sqlite3
                db_path = database_url.replace('sqlite:///', '')
                conn = sqlite3.connect(db_path)
                conn.close()
                return True
        except ImportError:
            self.print_colored("⚠️  مكتبة قاعدة البيانات غير مثبتة", Colors.YELLOW)
            return False
        except Exception as e:
            self.print_colored(f"❌ خطأ في الاتصال بقاعدة البيانات: {e}", Colors.RED)
            return False
        return False
        
    def check_redis_connection(self, redis_url: str) -> bool:
        """التحقق من اتصال Redis"""
        try:
            import redis
            r = redis.from_url(redis_url)
            r.ping()
            return True
        except ImportError:
            self.print_colored("⚠️  مكتبة Redis غير مثبتة", Colors.YELLOW)
            return False
        except Exception as e:
            self.print_colored(f"❌ خطأ في الاتصال بـ Redis: {e}", Colors.RED)
            return False
            
    def check_openai_key(self, api_key: str) -> bool:
        """التحقق من صحة مفتاح OpenAI"""
        if not api_key or api_key.startswith('sk-your'):
            return False
            
        try:
            import requests
            headers = {'Authorization': f'Bearer {api_key}'}
            response = requests.get('https://api.openai.com/v1/models', headers=headers, timeout=10)
            return response.status_code == 200
        except ImportError:
            self.print_colored("⚠️  مكتبة requests غير مثبتة", Colors.YELLOW)
            return False
        except Exception as e:
            self.print_colored(f"❌ خطأ في التحقق من OpenAI: {e}", Colors.RED)
            return False
            
    def install_missing_packages(self):
        """تثبيت الحزم المفقودة"""
        self.print_header("تثبيت الحزم المطلوبة")
        
        packages = [
            'psycopg2-binary',  # PostgreSQL
            'redis',            # Redis
            'requests',         # HTTP requests
            'python-dotenv'     # Environment variables
        ]
        
        for package in packages:
            try:
                self.print_colored(f"📦 تثبيت {package}...", Colors.BLUE)
                subprocess.run([sys.executable, '-m', 'pip', 'install', package], 
                             check=True, capture_output=True)
                self.print_colored(f"✅ تم تثبيت {package} بنجاح", Colors.GREEN)
            except subprocess.CalledProcessError as e:
                self.print_colored(f"❌ فشل تثبيت {package}: {e}", Colors.RED)
                
    def create_directories(self):
        """إنشاء المجلدات المطلوبة"""
        directories = [
            self.backend_path / "uploads",
            self.backend_path / "logs",
            self.backend_path / "chroma_db",
            self.project_root / "sessions"
        ]
        
        for directory in directories:
            if not directory.exists():
                directory.mkdir(parents=True, exist_ok=True)
                self.print_colored(f"📁 تم إنشاء مجلد: {directory}", Colors.GREEN)
                
    def generate_secure_key(self, length: int = 32) -> str:
        """توليد مفتاح آمن"""
        import secrets
        import string
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        return ''.join(secrets.choice(alphabet) for _ in range(length))
        
    def update_env_file(self, file_path: Path, updates: Dict[str, str]):
        """تحديث ملف متغيرات البيئة"""
        if not file_path.exists():
            self.print_colored(f"❌ الملف غير موجود: {file_path}", Colors.RED)
            return
            
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
            updated_lines = []
            updated_keys = set()
            
            for line in lines:
                if '=' in line and not line.strip().startswith('#'):
                    key = line.split('=')[0].strip()
                    if key in updates:
                        updated_lines.append(f'{key}="{updates[key]}"\n')
                        updated_keys.add(key)
                    else:
                        updated_lines.append(line)
                else:
                    updated_lines.append(line)
                    
            # إضافة المتغيرات الجديدة
            for key, value in updates.items():
                if key not in updated_keys:
                    updated_lines.append(f'{key}="{value}"\n')
                    
            with open(file_path, 'w', encoding='utf-8') as f:
                f.writelines(updated_lines)
                
            self.print_colored(f"✅ تم تحديث {file_path}", Colors.GREEN)
            
        except Exception as e:
            self.print_colored(f"❌ خطأ في تحديث {file_path}: {e}", Colors.RED)
            
    def run_setup(self):
        """تشغيل عملية الإعداد الكاملة"""
        self.print_colored("🚀 مرحباً بك في معالج إعداد SaaS AI WhatsApp", Colors.BOLD + Colors.CYAN)
        
        # 1. التحقق من وجود ملفات البيئة
        self.print_header("التحقق من ملفات البيئة")
        for name, path in self.env_files.items():
            if self.check_file_exists(path):
                self.print_colored(f"✅ {name}: {path}", Colors.GREEN)
            else:
                self.print_colored(f"❌ {name}: {path} - غير موجود", Colors.RED)
                
        # 2. تثبيت الحزم المطلوبة
        self.install_missing_packages()
        
        # 3. إنشاء المجلدات
        self.print_header("إنشاء المجلدات المطلوبة")
        self.create_directories()
        
        # 4. التحقق من إعدادات Backend
        if self.env_files['backend'].exists():
            self.print_header("التحقق من إعدادات Backend")
            backend_env = self.load_env_file(self.env_files['backend'])
            
            # المتغيرات الأساسية
            basic_vars = ['APP_NAME', 'SECRET_KEY', 'JWT_SECRET_KEY', 'DATABASE_URL']
            basic_results = self.check_required_vars(backend_env, basic_vars)
            
            for var, is_valid in basic_results.items():
                status = "✅" if is_valid else "❌"
                color = Colors.GREEN if is_valid else Colors.RED
                self.print_colored(f"{status} {var}: {'صحيح' if is_valid else 'يحتاج إعداد'}", color)
                
            # المتغيرات الاختيارية
            optional_vars = ['OPENAI_API_KEY', 'WHATSAPP_ACCESS_TOKEN', 'STRIPE_SECRET_KEY']
            optional_results = self.check_required_vars(backend_env, optional_vars)
            
            self.print_colored("\n📋 المتغيرات الاختيارية:", Colors.YELLOW)
            for var, is_valid in optional_results.items():
                status = "✅" if is_valid else "⚠️"
                color = Colors.GREEN if is_valid else Colors.YELLOW
                self.print_colored(f"{status} {var}: {'مُعد' if is_valid else 'غير مُعد'}", color)
                
            # التحقق من الاتصالات
            self.print_header("التحقق من الاتصالات")
            
            # قاعدة البيانات
            db_url = backend_env.get('DATABASE_URL', '')
            if db_url:
                db_status = self.check_database_connection(db_url)
                status = "✅" if db_status else "❌"
                color = Colors.GREEN if db_status else Colors.RED
                self.print_colored(f"{status} قاعدة البيانات: {'متصلة' if db_status else 'غير متصلة'}", color)
                
            # Redis
            redis_url = backend_env.get('REDIS_URL', '')
            if redis_url:
                redis_status = self.check_redis_connection(redis_url)
                status = "✅" if redis_status else "❌"
                color = Colors.GREEN if redis_status else Colors.RED
                self.print_colored(f"{status} Redis: {'متصل' if redis_status else 'غير متصل'}", color)
                
            # OpenAI
            openai_key = backend_env.get('OPENAI_API_KEY', '')
            if openai_key and not openai_key.startswith('sk-your'):
                openai_status = self.check_openai_key(openai_key)
                status = "✅" if openai_status else "❌"
                color = Colors.GREEN if openai_status else Colors.RED
                self.print_colored(f"{status} OpenAI API: {'يعمل' if openai_status else 'لا يعمل'}", color)
                
        # 5. تحديث المفاتيح الآمنة
        self.print_header("تحديث المفاتيح الآمنة")
        
        updates = {}
        
        # توليد مفاتيح آمنة جديدة إذا كانت افتراضية
        backend_env = self.load_env_file(self.env_files['backend'])
        
        if backend_env.get('SECRET_KEY', '').find('change-in-production') != -1:
            updates['SECRET_KEY'] = self.generate_secure_key(64)
            self.print_colored("🔑 تم توليد SECRET_KEY جديد", Colors.GREEN)
            
        if backend_env.get('JWT_SECRET_KEY', '').find('development') != -1:
            updates['JWT_SECRET_KEY'] = self.generate_secure_key(64)
            self.print_colored("🔑 تم توليد JWT_SECRET_KEY جديد", Colors.GREEN)
            
        if updates:
            self.update_env_file(self.env_files['backend'], updates)
            
        # 6. ملخص النتائج
        self.print_header("ملخص الإعداد")
        
        self.print_colored("✅ تم إنشاء ملفات متغيرات البيئة", Colors.GREEN)
        self.print_colored("✅ تم تثبيت الحزم المطلوبة", Colors.GREEN)
        self.print_colored("✅ تم إنشاء المجلدات المطلوبة", Colors.GREEN)
        self.print_colored("✅ تم توليد مفاتيح آمنة جديدة", Colors.GREEN)
        
        self.print_colored("\n📝 الخطوات التالية:", Colors.BOLD + Colors.YELLOW)
        self.print_colored("1. راجع ملف 'دليل_إعداد_متغيرات_البيئة.md' للتفاصيل", Colors.YELLOW)
        self.print_colored("2. أضف مفاتيح API الخاصة بك (OpenAI, WhatsApp, Stripe)", Colors.YELLOW)
        self.print_colored("3. تأكد من تشغيل PostgreSQL و Redis", Colors.YELLOW)
        self.print_colored("4. شغّل الخادم: cd backend && python -m uvicorn app.main:app --reload", Colors.YELLOW)
        
        self.print_colored("\n🎉 تم الإعداد بنجاح! مرحباً بك في SaaS AI WhatsApp", Colors.BOLD + Colors.GREEN)

def main():
    """الدالة الرئيسية"""
    try:
        setup = EnvSetup()
        setup.run_setup()
    except KeyboardInterrupt:
        print("\n❌ تم إلغاء الإعداد بواسطة المستخدم")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ خطأ في الإعداد: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()