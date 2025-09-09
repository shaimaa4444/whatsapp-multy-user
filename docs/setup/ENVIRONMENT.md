# 🔧 دليل متغيرات البيئة

> دليل شامل لإعداد وإدارة متغيرات البيئة في جميع بيئات المشروع

## 📋 جدول المحتويات

- [نظرة عامة](#نظرة-عامة)
- [متغيرات البيئة الأساسية](#متغيرات-البيئة-الأساسية)
- [إعدادات قواعد البيانات](#إعدادات-قواعد-البيانات)
- [مفاتيح API الخارجية](#مفاتيح-api-الخارجية)
- [إعدادات الأمان](#إعدادات-الأمان)
- [إعدادات البيئات المختلفة](#إعدادات-البيئات-المختلفة)
- [سكريبت التحقق](#سكريبت-التحقق)
- [أفضل الممارسات](#أفضل-الممارسات)

## 🌍 نظرة عامة

يستخدم المشروع متغيرات البيئة لإدارة الإعدادات الحساسة والتكوينات المختلفة. هذا يضمن:

- **الأمان**: عدم تخزين المفاتيح الحساسة في الكود
- **المرونة**: تغيير الإعدادات حسب البيئة
- **سهولة النشر**: إعدادات مختلفة لكل بيئة

## 🔑 متغيرات البيئة الأساسية

### ملف `.env` الرئيسي

```env
# =============================================================================
# إعدادات البيئة الأساسية
# =============================================================================

# نوع البيئة (development, testing, production)
ENVIRONMENT=development

# تفعيل وضع التطوير
DEBUG=true

# منفذ الخادم
PORT=8000

# عنوان الخادم
HOST=0.0.0.0

# المجال الأساسي
BASE_URL=http://localhost:8000

# عنوان Frontend
FRONTEND_URL=http://localhost:3000

# =============================================================================
# إعدادات CORS
# =============================================================================

# المجالات المسموحة
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# الطرق المسموحة
ALLOWED_METHODS=GET,POST,PUT,DELETE,OPTIONS

# Headers المسموحة
ALLOWED_HEADERS=*
```

## 🗄️ إعدادات قواعد البيانات

### PostgreSQL (الأساسية)
```env
# =============================================================================
# قاعدة البيانات الرئيسية - PostgreSQL
# =============================================================================

# رابط قاعدة البيانات الكامل
DATABASE_URL=postgresql://username:password@localhost:5432/whatsapp_ai

# أو إعدادات منفصلة
DB_HOST=localhost
DB_PORT=5432
DB_NAME=whatsapp_ai
DB_USER=postgres
DB_PASSWORD=your_secure_password

# إعدادات الاتصال
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=30
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=3600

# SSL Mode (disable, allow, prefer, require)
DB_SSL_MODE=prefer
```

### Supabase (البديل المُدار)
```env
# =============================================================================
# Supabase Configuration
# =============================================================================

# Supabase Project URL
SUPABASE_URL=https://your-project.supabase.co

# Supabase Anon Key (للعمليات العامة)
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# Supabase Service Role Key (للعمليات الإدارية)
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# JWT Secret (من Supabase Settings)
SUPABASE_JWT_SECRET=your-jwt-secret
```

### Redis (التخزين المؤقت)
```env
# =============================================================================
# Redis Configuration
# =============================================================================

# رابط Redis الكامل
REDIS_URL=redis://localhost:6379/0

# أو إعدادات منفصلة
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# إعدادات الاتصال
REDIS_MAX_CONNECTIONS=20
REDIS_RETRY_ON_TIMEOUT=true
REDIS_SOCKET_TIMEOUT=5

# TTL افتراضي (بالثواني)
REDIS_DEFAULT_TTL=3600
```

### Vector Database (ChromaDB)
```env
# =============================================================================
# Vector Database - ChromaDB
# =============================================================================

# مسار قاعدة البيانات المحلية
CHROMA_DB_PATH=./chroma_db

# أو خادم ChromaDB خارجي
CHROMA_DB_HOST=localhost
CHROMA_DB_PORT=8001

# اسم المجموعة الافتراضية
CHROMA_COLLECTION_NAME=knowledge_base

# نموذج التضمين
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

## 🔌 مفاتيح API الخارجية

### OpenAI
```env
# =============================================================================
# OpenAI Configuration
# =============================================================================

# مفتاح API
OPENAI_API_KEY=sk-proj-...

# النموذج الافتراضي
OPENAI_MODEL=gpt-4-turbo-preview

# النموذج للمهام البسيطة
OPENAI_CHEAP_MODEL=gpt-3.5-turbo

# الحد الأقصى للرموز
OPENAI_MAX_TOKENS=4000

# درجة الحرارة (الإبداع)
OPENAI_TEMPERATURE=0.7

# منظمة (اختياري)
OPENAI_ORGANIZATION=org-...
```

### WhatsApp Business API
```env
# =============================================================================
# WhatsApp Business API
# =============================================================================

# رمز الوصول
WHATSAPP_ACCESS_TOKEN=your-access-token

# رمز التحقق (للـ webhook)
WHATSAPP_VERIFY_TOKEN=your-verify-token

# معرف رقم الهاتف
WHATSAPP_PHONE_NUMBER_ID=123456789

# معرف تطبيق WhatsApp
WHATSAPP_APP_ID=your-app-id

# سر التطبيق
WHATSAPP_APP_SECRET=your-app-secret

# إصدار API
WHATSAPP_API_VERSION=v18.0

# URL الأساسي
WHATSAPP_BASE_URL=https://graph.facebook.com
```

### خدمات التخزين (AWS S3)
```env
# =============================================================================
# AWS S3 Storage
# =============================================================================

# مفاتيح الوصول
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=your-secret-key

# المنطقة
AWS_REGION=us-east-1

# اسم الـ bucket
S3_BUCKET_NAME=whatsapp-ai-storage

# مجلد الملفات
S3_MEDIA_FOLDER=media

# مجلد النسخ الاحتياطية
S3_BACKUP_FOLDER=backups

# CDN URL (اختياري)
CDN_URL=https://cdn.yourplatform.com
```

## 🔒 إعدادات الأمان

### JWT والتشفير
```env
# =============================================================================
# Security Configuration
# =============================================================================

# مفتاح JWT (32 حرف على الأقل)
JWT_SECRET=your-super-secret-jwt-key-32-chars-min

# مدة انتهاء JWT (بالدقائق)
JWT_EXPIRATION_MINUTES=1440

# مفتاح التشفير (32 حرف بالضبط)
ENCRYPTION_KEY=your-32-character-encryption-key

# Salt للكلمات السرية
PASSWORD_SALT=your-password-salt

# عدد جولات التشفير
BCRYPT_ROUNDS=12
```

### Rate Limiting
```env
# =============================================================================
# Rate Limiting
# =============================================================================

# الحد الأقصى للطلبات في الدقيقة
RATE_LIMIT_PER_MINUTE=60

# الحد الأقصى للطلبات في الساعة
RATE_LIMIT_PER_HOUR=1000

# الحد الأقصى للطلبات في اليوم
RATE_LIMIT_PER_DAY=10000

# تفعيل Rate Limiting
ENABLE_RATE_LIMITING=true
```

### HTTPS والشهادات
```env
# =============================================================================
# HTTPS Configuration (Production)
# =============================================================================

# تفعيل HTTPS
ENABLE_HTTPS=false

# مسار شهادة SSL
SSL_CERT_PATH=/path/to/certificate.crt

# مسار المفتاح الخاص
SSL_KEY_PATH=/path/to/private.key

# تفعيل إعادة التوجيه لـ HTTPS
FORCE_HTTPS=false
```

## 🌐 إعدادات البيئات المختلفة

### بيئة التطوير (`.env.development`)
```env
# Development Environment
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG

# قواعد بيانات محلية
DATABASE_URL=postgresql://postgres:password@localhost:5432/whatsapp_ai_dev
REDIS_URL=redis://localhost:6379/0

# URLs محلية
BASE_URL=http://localhost:8000
FRONTEND_URL=http://localhost:3000

# تفعيل أدوات التطوير
ENABLE_DOCS=true
ENABLE_RELOAD=true
ENABLE_CORS=true
```

### بيئة الاختبار (`.env.testing`)
```env
# Testing Environment
ENVIRONMENT=testing
DEBUG=false
LOG_LEVEL=WARNING

# قواعد بيانات الاختبار
DATABASE_URL=postgresql://postgres:password@localhost:5432/whatsapp_ai_test
REDIS_URL=redis://localhost:6379/1

# تعطيل الخدمات الخارجية
ENABLE_WHATSAPP=false
ENABLE_OPENAI=false
ENABLE_EMAIL=false

# إعدادات اختبار
TEST_USER_EMAIL=test@example.com
TEST_USER_PASSWORD=testpassword123
```

### بيئة الإنتاج (`.env.production`)
```env
# Production Environment
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# قواعد بيانات الإنتاج
DATABASE_URL=postgresql://user:pass@prod-db:5432/whatsapp_ai
REDIS_URL=redis://prod-redis:6379/0

# URLs الإنتاج
BASE_URL=https://api.yourplatform.com
FRONTEND_URL=https://yourplatform.com

# أمان الإنتاج
ENABLE_HTTPS=true
FORCE_HTTPS=true
ENABLE_RATE_LIMITING=true

# تعطيل أدوات التطوير
ENABLE_DOCS=false
ENABLE_RELOAD=false
```

## 🔍 سكريبت التحقق

إنشاء سكريبت للتحقق من متغيرات البيئة:

### `scripts/check_environment.py`
```python
#!/usr/bin/env python3
"""
سكريبت للتحقق من متغيرات البيئة المطلوبة
"""

import os
import sys
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum

class EnvVarType(Enum):
    REQUIRED = "required"
    OPTIONAL = "optional"
    SENSITIVE = "sensitive"

@dataclass
class EnvVar:
    name: str
    type: EnvVarType
    description: str
    default: Optional[str] = None
    validation: Optional[callable] = None

# قائمة متغيرات البيئة المطلوبة
REQUIRED_ENV_VARS = [
    # أساسية
    EnvVar("ENVIRONMENT", EnvVarType.REQUIRED, "نوع البيئة"),
    EnvVar("DATABASE_URL", EnvVarType.REQUIRED, "رابط قاعدة البيانات"),
    EnvVar("REDIS_URL", EnvVarType.REQUIRED, "رابط Redis"),
    
    # أمان
    EnvVar("JWT_SECRET", EnvVarType.SENSITIVE, "مفتاح JWT"),
    EnvVar("ENCRYPTION_KEY", EnvVarType.SENSITIVE, "مفتاح التشفير"),
    
    # APIs خارجية
    EnvVar("OPENAI_API_KEY", EnvVarType.SENSITIVE, "مفتاح OpenAI"),
    EnvVar("WHATSAPP_ACCESS_TOKEN", EnvVarType.SENSITIVE, "رمز WhatsApp"),
    
    # اختيارية
    EnvVar("DEBUG", EnvVarType.OPTIONAL, "وضع التطوير", "false"),
    EnvVar("PORT", EnvVarType.OPTIONAL, "منفذ الخادم", "8000"),
]

def validate_url(value: str) -> bool:
    """التحقق من صحة الرابط"""
    return value.startswith(('http://', 'https://', 'postgresql://', 'redis://'))

def validate_jwt_secret(value: str) -> bool:
    """التحقق من قوة مفتاح JWT"""
    return len(value) >= 32

def validate_encryption_key(value: str) -> bool:
    """التحقق من مفتاح التشفير"""
    return len(value) == 32

def check_environment() -> Dict[str, any]:
    """فحص جميع متغيرات البيئة"""
    results = {
        'valid': True,
        'errors': [],
        'warnings': [],
        'info': []
    }
    
    print("🔍 فحص متغيرات البيئة...\n")
    
    for env_var in REQUIRED_ENV_VARS:
        value = os.getenv(env_var.name)
        
        # التحقق من وجود المتغير
        if not value:
            if env_var.type == EnvVarType.REQUIRED:
                results['errors'].append(f"❌ {env_var.name}: مطلوب - {env_var.description}")
                results['valid'] = False
            elif env_var.default:
                results['warnings'].append(f"⚠️  {env_var.name}: استخدام القيمة الافتراضية '{env_var.default}'")
                value = env_var.default
            continue
        
        # التحقق من صحة القيمة
        if env_var.validation and not env_var.validation(value):
            results['errors'].append(f"❌ {env_var.name}: قيمة غير صحيحة")
            results['valid'] = False
            continue
        
        # عرض المعلومات
        if env_var.type == EnvVarType.SENSITIVE:
            display_value = f"{value[:8]}..." if len(value) > 8 else "***"
        else:
            display_value = value
        
        results['info'].append(f"✅ {env_var.name}: {display_value}")
    
    return results

def test_database_connection():
    """اختبار الاتصال بقاعدة البيانات"""
    try:
        import psycopg2
        from urllib.parse import urlparse
        
        db_url = os.getenv('DATABASE_URL')
        if not db_url:
            return False, "DATABASE_URL غير موجود"
        
        # تحليل الرابط
        parsed = urlparse(db_url)
        
        # محاولة الاتصال
        conn = psycopg2.connect(
            host=parsed.hostname,
            port=parsed.port or 5432,
            database=parsed.path[1:],  # إزالة /
            user=parsed.username,
            password=parsed.password
        )
        conn.close()
        
        return True, "الاتصال بقاعدة البيانات ناجح"
        
    except Exception as e:
        return False, f"فشل الاتصال بقاعدة البيانات: {str(e)}"

def test_redis_connection():
    """اختبار الاتصال بـ Redis"""
    try:
        import redis
        from urllib.parse import urlparse
        
        redis_url = os.getenv('REDIS_URL')
        if not redis_url:
            return False, "REDIS_URL غير موجود"
        
        # الاتصال بـ Redis
        r = redis.from_url(redis_url)
        r.ping()
        
        return True, "الاتصال بـ Redis ناجح"
        
    except Exception as e:
        return False, f"فشل الاتصال بـ Redis: {str(e)}"

def main():
    """الدالة الرئيسية"""
    print("🚀 فحص إعدادات البيئة - SaaS WhatsApp AI\n")
    
    # فحص متغيرات البيئة
    results = check_environment()
    
    # عرض النتائج
    if results['info']:
        print("📋 متغيرات البيئة الموجودة:")
        for info in results['info']:
            print(f"  {info}")
        print()
    
    if results['warnings']:
        print("⚠️  تحذيرات:")
        for warning in results['warnings']:
            print(f"  {warning}")
        print()
    
    if results['errors']:
        print("❌ أخطاء:")
        for error in results['errors']:
            print(f"  {error}")
        print()
    
    # اختبار الاتصالات
    print("🔗 اختبار الاتصالات:")
    
    # قاعدة البيانات
    db_success, db_message = test_database_connection()
    print(f"  {'✅' if db_success else '❌'} قاعدة البيانات: {db_message}")
    
    # Redis
    redis_success, redis_message = test_redis_connection()
    print(f"  {'✅' if redis_success else '❌'} Redis: {redis_message}")
    
    print()
    
    # النتيجة النهائية
    if results['valid'] and db_success and redis_success:
        print("🎉 جميع الإعدادات صحيحة! يمكنك تشغيل المشروع.")
        sys.exit(0)
    else:
        print("💥 يوجد مشاكل في الإعدادات. يرجى إصلاحها قبل المتابعة.")
        sys.exit(1)

if __name__ == "__main__":
    main()
```

### تشغيل سكريبت التحقق
```bash
# تشغيل السكريبت
python scripts/check_environment.py

# أو جعله قابل للتنفيذ
chmod +x scripts/check_environment.py
./scripts/check_environment.py
```

## 📝 أفضل الممارسات

### 1. أمان المتغيرات
- **لا تضع** مفاتيح API في الكود أبداً
- **استخدم** ملفات `.env` منفصلة لكل بيئة
- **أضف** `.env` إلى `.gitignore`
- **استخدم** خدمات إدارة الأسرار في الإنتاج

### 2. تنظيم الملفات
```
.
├── .env.example          # قالب للمطورين
├── .env.development      # بيئة التطوير
├── .env.testing         # بيئة الاختبار
├── .env.production      # بيئة الإنتاج (لا تضعها في Git)
└── .gitignore           # تجاهل ملفات .env
```

### 3. التوثيق
- **وثق** كل متغير ودوره
- **حدد** القيم الافتراضية
- **اذكر** المتطلبات الخاصة

### 4. التحقق والاختبار
- **اختبر** الاتصالات قبل التشغيل
- **تحقق** من صحة القيم
- **استخدم** سكريبت التحقق في CI/CD

### 5. النسخ الاحتياطي
- **احتفظ** بنسخة آمنة من الإعدادات
- **استخدم** خدمات إدارة الأسرار
- **وثق** عملية الاستعادة

## 🚨 تحذيرات أمنية

### ❌ لا تفعل
- وضع مفاتيح API في الكود
- رفع ملفات `.env` إلى Git
- استخدام كلمات سر ضعيفة
- مشاركة مفاتيح الإنتاج

### ✅ افعل
- استخدم متغيرات البيئة
- قم بتشفير البيانات الحساسة
- استخدم خدمات إدارة الأسرار
- راجع الأذونات بانتظام

---

**التالي**: [إعداد قاعدة البيانات](SUPABASE_SETUP.md)