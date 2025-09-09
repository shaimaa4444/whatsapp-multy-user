# 🚀 دليل الإعداد والتشغيل السريع - SaaS AI WhatsApp

مرحباً بك في مشروع SaaS AI WhatsApp! هذا الدليل سيساعدك على إعداد وتشغيل المشروع بسهولة.

## 📋 المتطلبات الأساسية

### البرامج المطلوبة
- **Python 3.8+** - [تحميل من هنا](https://python.org)
- **PostgreSQL** (اختياري) - [تحميل من هنا](https://postgresql.org)
- **Redis** (اختياري) - [تحميل من هنا](https://redis.io)
- **Git** - [تحميل من هنا](https://git-scm.com)

### مفاتيح API (اختيارية)
- **OpenAI API Key** - للذكاء الاصطناعي
- **WhatsApp Business API** - لتكامل واتساب
- **Stripe Keys** - للمدفوعات

## 🎯 طرق التشغيل السريع

### 1. التشغيل التلقائي (الأسهل) 🌟

#### على Windows:
```bash
# PowerShell (الأفضل)
.\start.ps1

# أو Command Prompt
start.bat

# أو Python
python start.py
```

#### على Linux/Mac:
```bash
python3 start.py
```

### 2. الإعداد اليدوي

```bash
# 1. إعداد متغيرات البيئة
python setup_env.py

# 2. تثبيت التبعيات
cd backend
pip install -r requirements.txt

# 3. تشغيل الخادم
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## 📁 ملفات الإعداد المتوفرة

| الملف | الوصف | الاستخدام |
|-------|--------|----------|
| `setup_env.py` | معالج إعداد شامل | `python setup_env.py` |
| `start.py` | تشغيل سريع بـ Python | `python start.py` |
| `start.bat` | تشغيل سريع لـ Windows | `start.bat` |
| `start.ps1` | تشغيل متقدم بـ PowerShell | `.\start.ps1` |

## ⚙️ ملفات متغيرات البيئة

### الملفات المُنشأة تلقائياً:
- `.env` - إعدادات المشروع الرئيسية
- `backend/.env` - إعدادات الخادم الخلفي

### الإعدادات الأساسية (تعمل افتراضياً):
```env
# قاعدة البيانات
DATABASE_URL=sqlite:///./app.db

# الأمان
SECRET_KEY=تم_توليده_تلقائياً
JWT_SECRET_KEY=تم_توليده_تلقائياً

# الخادم
HOST=0.0.0.0
PORT=8000
DEBUG=true
```

### الإعدادات المتقدمة (تحتاج تخصيص):
```env
# الذكاء الاصطناعي
OPENAI_API_KEY=sk-your-openai-key

# واتساب
WHATSAPP_ACCESS_TOKEN=your-whatsapp-token
WHATSAPP_PHONE_NUMBER_ID=your-phone-id

# المدفوعات
STRIPE_SECRET_KEY=sk_test_your-stripe-key
STRIPE_PUBLISHABLE_KEY=pk_test_your-stripe-key

# قاعدة البيانات (للإنتاج)
DATABASE_URL=postgresql://user:password@localhost:5432/saas_ai_whatsapp

# Redis
REDIS_URL=redis://localhost:6379/0
```

## 🔧 ميزات معالج الإعداد

### `setup_env.py` يقوم بـ:
- ✅ إنشاء ملفات متغيرات البيئة
- ✅ توليد مفاتيح أمان قوية
- ✅ التحقق من التبعيات
- ✅ إنشاء المجلدات المطلوبة
- ✅ اختبار الاتصالات
- ✅ تقرير شامل عن الحالة

### `start.ps1` يوفر:
- 🔍 فحص شامل للبيئة
- 📦 تثبيت التبعيات تلقائياً
- 🚀 تشغيل الخادم مع المراقبة
- 📊 عرض الروابط المهمة
- 🎨 واجهة ملونة وتفاعلية

## 🌐 الروابط المهمة بعد التشغيل

| الرابط | الوصف |
|--------|--------|
| http://localhost:8000 | التطبيق الرئيسي |
| http://localhost:8000/docs | توثيق API التفاعلي |
| http://localhost:8000/redoc | توثيق API المتقدم |
| http://localhost:8000/health | فحص حالة الخادم |
| http://localhost:8000/admin | لوحة الإدارة |

## 🗂️ هيكل المشروع

```
SaaS AI Whatsapp/
├── 📁 backend/                 # الخادم الخلفي
│   ├── 📁 app/                # كود التطبيق
│   ├── 📄 .env               # إعدادات Backend
│   ├── 📄 requirements.txt   # التبعيات
│   └── 📄 main.py           # نقطة البداية
├── 📄 .env                   # إعدادات المشروع
├── 📄 setup_env.py          # معالج الإعداد
├── 📄 start.py              # تشغيل Python
├── 📄 start.bat             # تشغيل Windows
├── 📄 start.ps1             # تشغيل PowerShell
└── 📄 دليل_إعداد_متغيرات_البيئة.md
```

## 🚨 حل المشاكل الشائعة

### مشكلة: Python غير موجود
```bash
# تأكد من تثبيت Python
python --version
# أو
python3 --version
```

### مشكلة: خطأ في التبعيات
```bash
# تحديث pip
python -m pip install --upgrade pip

# إعادة تثبيت التبعيات
cd backend
pip install -r requirements.txt --force-reinstall
```

### مشكلة: خطأ في قاعدة البيانات
```bash
# استخدام SQLite (افتراضي)
DATABASE_URL=sqlite:///./app.db

# أو تثبيت PostgreSQL
pip install psycopg2-binary
```

### مشكلة: المنفذ مشغول
```bash
# تغيير المنفذ في .env
PORT=8001

# أو إيقاف العملية المشغلة للمنفذ
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

## 🔐 الأمان

### للتطوير:
- ✅ مفاتيح آمنة مولدة تلقائياً
- ✅ SQLite لسهولة البداية
- ✅ CORS مفعل للتطوير

### للإنتاج:
- 🔒 استخدم PostgreSQL
- 🔒 فعّل HTTPS
- 🔒 استخدم متغيرات بيئة آمنة
- 🔒 عطّل وضع التطوير

## 📞 الدعم والمساعدة

### الملفات المرجعية:
- `دليل_إعداد_متغيرات_البيئة.md` - دليل شامل للإعدادات
- `تقرير_نهائي_المكتبات.md` - تقرير المكتبات المثبتة

### الأوامر المفيدة:
```bash
# فحص الحالة
python setup_env.py

# إعادة تشغيل
Ctrl+C ثم python start.py

# تحديث التبعيات
pip install -r backend/requirements.txt --upgrade

# تشغيل الاختبارات
cd backend && python -m pytest
```

## 🎉 البداية السريعة (30 ثانية)

1. **تحميل المشروع**
   ```bash
   git clone <repository-url>
   cd "SaaS AI Whatsapp"
   ```

2. **التشغيل التلقائي**
   ```bash
   # Windows PowerShell
   .\start.ps1
   
   # أو أي نظام
   python start.py
   ```

3. **فتح المتصفح**
   - انتقل إلى: http://localhost:8000
   - استمتع بالتطبيق! 🎊

---

**💡 نصيحة:** ابدأ بـ `python start.py` أو `.\start.ps1` - سيتولى كل شيء تلقائياً!

**🔗 روابط سريعة:**
- [التطبيق](http://localhost:8000) | [API Docs](http://localhost:8000/docs) | [الإدارة](http://localhost:8000/admin)

---
*تم إنشاء هذا الدليل تلقائياً بواسطة معالج الإعداد* ✨