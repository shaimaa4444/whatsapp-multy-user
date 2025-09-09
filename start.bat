@echo off
chcp 65001 >nul
color 0B

echo.
echo ========================================
echo    🚀 SaaS AI WhatsApp - التشغيل السريع
echo ========================================
echo.

REM التحقق من وجود Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python غير مثبت أو غير موجود في PATH
    echo يرجى تثبيت Python 3.8+ من https://python.org
    pause
    exit /b 1
)

echo ✅ Python متوفر

REM التحقق من وجود ملفات البيئة
if not exist ".env" (
    echo ⚠️  ملف .env غير موجود في المجلد الرئيسي
    set NEED_SETUP=1
)

if not exist "backend\.env" (
    echo ⚠️  ملف .env غير موجود في مجلد backend
    set NEED_SETUP=1
)

REM تشغيل الإعداد إذا لزم الأمر
if defined NEED_SETUP (
    echo.
    echo 🔧 تشغيل معالج الإعداد...
    python setup_env.py
    if %errorlevel% neq 0 (
        echo ❌ فشل في الإعداد
        pause
        exit /b 1
    )
    echo.
)

REM التحقق من مجلد backend
if not exist "backend" (
    echo ❌ مجلد backend غير موجود
    pause
    exit /b 1
)

REM التحقق من ملف main.py
if not exist "backend\app\main.py" (
    echo ❌ ملف main.py غير موجود في backend/app/
    pause
    exit /b 1
)

echo.
echo 🔥 تشغيل خادم FastAPI...
echo 📍 الرابط: http://localhost:8000
echo 📖 التوثيق: http://localhost:8000/docs
echo 📊 المراقبة: http://localhost:8000/redoc
echo.
echo ⏹️  للإيقاف: اضغط Ctrl+C
echo.

REM الانتقال إلى مجلد backend
cd backend

REM تشغيل الخادم
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

REM العودة إلى المجلد الرئيسي
cd ..

echo.
echo 👋 تم إيقاف الخادم
pause