# دليل إعداد Supabase لمشروع SaaS AI WhatsApp

## 📋 نظرة عامة

هذا الدليل يوضح كيفية ربط مشروع SaaS AI WhatsApp بقاعدة بيانات Supabase PostgreSQL.

## 🚀 الخطوات السريعة

### 1. إنشاء مشروع Supabase

1. اذهب إلى [Supabase Dashboard](https://supabase.com/dashboard)
2. انقر على "New Project"
3. اختر Organization أو أنشئ واحدة جديدة
4. أدخل تفاصيل المشروع:
   - **Name**: `saas-ai-whatsapp`
   - **Database Password**: كلمة مرور قوية (احفظها!)
   - **Region**: اختر الأقرب لك
5. انقر "Create new project"

### 2. الحصول على معلومات الاتصال

بعد إنشاء المشروع:

1. اذهب إلى **Settings** > **Database**
2. انسخ **Connection string** من قسم "Connection parameters"
3. اذهب إلى **Settings** > **API**
4. انسخ:
   - **Project URL**
   - **anon public key**
   - **service_role secret key**

### 3. إعداد متغيرات البيئة

```bash
# انسخ ملف الإعداد
cp .env.supabase.example .env
```

ثم حدث الملف `.env` بالمعلومات التالية:

```env
# استبدل [YOUR-PROJECT-REF] برقم مشروعك
# استبدل [YOUR-PASSWORD] بكلمة مرور قاعدة البيانات

# Supabase Database
SUPABASE_DATABASE_URL="postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres"
DATABASE_URL="postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres"
ASYNC_DATABASE_URL="postgresql+asyncpg://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres"

# Supabase API
SUPABASE_URL="https://[YOUR-PROJECT-REF].supabase.co"
SUPABASE_ANON_KEY="[YOUR-ANON-KEY]"
SUPABASE_SERVICE_ROLE_KEY="[YOUR-SERVICE-ROLE-KEY]"
```

### 4. تثبيت المكتبات المطلوبة

```bash
pip install -r requirements.txt
```

### 5. إنشاء الجداول

```bash
# اختبار الاتصال وإنشاء الجداول
python supabase_setup.py
```

### 6. تشغيل الخادم

```bash
# تشغيل الخادم مع قاعدة البيانات الجديدة
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## 🔧 الإعداد المتقدم

### إعداد Row Level Security (RLS)

Supabase يستخدم RLS لحماية البيانات. لإعداده:

1. اذهب إلى **Authentication** > **Policies**
2. أنشئ policies للجداول المطلوبة:

```sql
-- Policy للمستخدمين
CREATE POLICY "Users can view own data" ON users
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update own data" ON users
    FOR UPDATE USING (auth.uid() = id);

-- Policy للرسائل
CREATE POLICY "Users can view own messages" ON messages
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own messages" ON messages
    FOR INSERT WITH CHECK (auth.uid() = user_id);
```

### إعداد Real-time Subscriptions

لتفعيل Real-time للجداول:

1. اذهب إلى **Database** > **Replication**
2. فعّل Realtime للجداول المطلوبة:
   - `messages`
   - `conversations`
   - `notifications`

### إعداد Storage للملفات

1. اذهب إلى **Storage**
2. أنشئ buckets جديدة:
   - `avatars` (للصور الشخصية)
   - `attachments` (للمرفقات)
   - `media` (للوسائط)

```sql
-- إنشاء bucket للمرفقات
INSERT INTO storage.buckets (id, name, public)
VALUES ('attachments', 'attachments', true);

-- Policy للمرفقات
CREATE POLICY "Users can upload attachments" ON storage.objects
    FOR INSERT WITH CHECK (bucket_id = 'attachments' AND auth.uid()::text = (storage.foldername(name))[1]);
```

## 🧪 اختبار الإعداد

### اختبار الاتصال

```python
# اختبار سريع
from app.integrations.supabase_client import test_supabase_connection

if test_supabase_connection():
    print("✅ الاتصال يعمل بنجاح!")
else:
    print("❌ فشل الاتصال")
```

### اختبار العمليات الأساسية

```python
from app.integrations.supabase_client import get_supabase_client

client = get_supabase_client()

# إنشاء مستخدم تجريبي
result = client.create_user(
    email="test@example.com",
    password="testpassword123",
    user_data={"name": "Test User"}
)

print(f"نتيجة إنشاء المستخدم: {result}")
```

## 🔍 استكشاف الأخطاء

### مشاكل شائعة وحلولها

#### 1. خطأ في الاتصال
```
connection to server at "db.xxx.supabase.co" failed
```
**الحل:**
- تأكد من صحة كلمة المرور
- تأكد من صحة رقم المشروع في الرابط
- تحقق من إعدادات الشبكة/Firewall

#### 2. خطأ في المصادقة
```
Invalid API key
```
**الحل:**
- تأكد من صحة SUPABASE_ANON_KEY
- تأكد من صحة SUPABASE_URL

#### 3. خطأ في الصلاحيات
```
RLS policy violation
```
**الحل:**
- تأكد من إعداد RLS policies بشكل صحيح
- استخدم service_role key للعمليات الإدارية

### فحص الاتصال يدوياً

```bash
# اختبار الاتصال بـ psql
psql "postgresql://postgres:[PASSWORD]@db.[PROJECT-REF].supabase.co:5432/postgres"

# اختبار API
curl -X GET 'https://[PROJECT-REF].supabase.co/rest/v1/users' \
-H "apikey: [ANON-KEY]" \
-H "Authorization: Bearer [ANON-KEY]"
```

## 📊 مراقبة الأداء

### Dashboard Supabase

1. **Database**: مراقبة استخدام قاعدة البيانات
2. **Auth**: إحصائيات المستخدمين
3. **Storage**: استخدام التخزين
4. **Logs**: سجلات النظام

### إعداد التنبيهات

1. اذهب إلى **Settings** > **Billing**
2. فعّل التنبيهات عند:
   - استخدام 80% من قاعدة البيانات
   - استخدام 80% من التخزين
   - عدد كبير من الطلبات

## 🚀 النشر في الإنتاج

### متغيرات البيئة للإنتاج

```env
# Production Settings
ENVIRONMENT="production"
DEBUG=False
DATABASE_ECHO=False

# Security
SECRET_KEY="your-super-secure-secret-key"
ALLOWED_HOSTS="yourdomain.com,www.yourdomain.com"

# Database Pool Settings
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=40
```

### أفضل الممارسات

1. **الأمان:**
   - استخدم كلمات مرور قوية
   - فعّل RLS على جميع الجداول
   - استخدم service_role key فقط في الخادم

2. **الأداء:**
   - استخدم Connection Pooling
   - فعّل Database Indexes
   - راقب استعلامات قاعدة البيانات

3. **النسخ الاحتياطي:**
   - فعّل Point-in-time Recovery
   - أنشئ نسخ احتياطية دورية
   - اختبر استعادة البيانات

## 📞 الدعم

- **Supabase Docs**: https://supabase.com/docs
- **Community**: https://github.com/supabase/supabase/discussions
- **Discord**: https://discord.supabase.com

## 🎯 الخطوات التالية

بعد إعداد Supabase بنجاح:

1. ✅ إعداد المصادقة (Authentication)
2. ✅ إنشاء APIs للمستخدمين
3. ✅ إعداد Real-time للرسائل
4. ✅ إعداد File Storage
5. ✅ إعداد النسخ الاحتياطي
6. ✅ اختبار الأداء
7. ✅ النشر في الإنتاج

---

**ملاحظة**: احرص على حفظ كلمات المرور والمفاتيح في مكان آمن ولا تشاركها في الكود المصدري.