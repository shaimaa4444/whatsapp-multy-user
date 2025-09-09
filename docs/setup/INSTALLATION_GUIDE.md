# 🚀 دليل التثبيت والإعداد

> دليل شامل لتثبيت وإعداد منصة SaaS WhatsApp AI في بيئات مختلفة

## 📋 جدول المحتويات

- [المتطلبات الأساسية](#المتطلبات-الأساسية)
- [إعداد بيئة التطوير](#إعداد-بيئة-التطوير)
- [إعداد بيئة الاختبار](#إعداد-بيئة-الاختبار)
- [إعداد بيئة الإنتاج](#إعداد-بيئة-الإنتاج)
- [التحقق من التثبيت](#التحقق-من-التثبيت)
- [المشاكل الشائعة](#المشاكل-الشائعة)

## 🔧 المتطلبات الأساسية

### البرمجيات المطلوبة

| البرنامج | الإصدار المطلوب | الغرض |
|----------|-----------------|-------|
| **Node.js** | 18.0+ | Frontend (Next.js) |
| **Python** | 3.9+ | Backend (FastAPI) |
| **Docker** | 20.0+ | Containerization |
| **Docker Compose** | 2.0+ | Multi-container apps |
| **Git** | 2.30+ | Version control |

### قواعد البيانات

| قاعدة البيانات | الإصدار | الاستخدام |
|---------------|---------|----------|
| **PostgreSQL** | 14+ | البيانات الرئيسية |
| **Redis** | 6+ | Cache & Sessions |
| **ChromaDB** | Latest | Vector Database |

### خدمات خارجية مطلوبة

- **Supabase Account** (أو PostgreSQL محلي)
- **OpenAI API Key**
- **WhatsApp Business API**
- **AWS S3** (للملفات)

## 🛠️ إعداد بيئة التطوير

### الخطوة 1: استنساخ المشروع

```bash
# استنساخ المشروع
git clone https://github.com/your-username/saas-whatsapp-ai.git
cd saas-whatsapp-ai

# التحقق من البنية
ls -la
```

### الخطوة 2: إعداد متغيرات البيئة

```bash
# نسخ ملفات البيئة
cp .env.example .env
cp backend/.env.example backend/.env
cp packages/frontend/.env.example packages/frontend/.env.local
```

**تحرير ملف `.env` الرئيسي:**
```env
# Database
DATABASE_URL="postgresql://user:password@localhost:5432/whatsapp_ai"
REDIS_URL="redis://localhost:6379"

# API Keys
OPENAI_API_KEY="your-openai-key"
WHATSAPP_TOKEN="your-whatsapp-token"
WHATSAPP_VERIFY_TOKEN="your-verify-token"

# Security
JWT_SECRET="your-super-secret-jwt-key"
ENCRYPTION_KEY="your-32-char-encryption-key"

# Environment
ENVIRONMENT="development"
DEBUG=true
```

### الخطوة 3: تثبيت التبعيات

#### Backend (Python)
```bash
cd backend

# إنشاء بيئة افتراضية
python -m venv venv

# تفعيل البيئة الافتراضية
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# تثبيت التبعيات
pip install -r requirements.txt

# العودة للمجلد الرئيسي
cd ..
```

#### Frontend (Node.js)
```bash
cd packages/frontend

# تثبيت التبعيات
npm install
# أو
yarn install

# العودة للمجلد الرئيسي
cd ../..
```

### الخطوة 4: إعداد قواعد البيانات

#### باستخدام Docker (الأسهل)
```bash
# تشغيل قواعد البيانات
docker-compose -f docker-compose.dev.yml up -d postgres redis

# انتظار تشغيل الخدمات
sleep 10

# تشغيل المهاجرات
cd backend
python -m alembic upgrade head
cd ..
```

#### إعداد يدوي (PostgreSQL)
```bash
# إنشاء قاعدة البيانات
psql -U postgres -c "CREATE DATABASE whatsapp_ai;"

# تشغيل المهاجرات
cd backend
python -m alembic upgrade head
cd ..
```

### الخطوة 5: تشغيل المشروع

#### الطريقة الأولى: Docker Compose (موصى بها)
```bash
# تشغيل جميع الخدمات
docker-compose -f docker-compose.dev.yml up

# أو في الخلفية
docker-compose -f docker-compose.dev.yml up -d
```

#### الطريقة الثانية: تشغيل يدوي

**Terminal 1 - Backend:**
```bash
cd backend
python simple_main.py
# أو
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd packages/frontend
npm run dev
# أو
yarn dev
```

## 🧪 إعداد بيئة الاختبار

### إعداد قاعدة بيانات الاختبار
```bash
# إنشاء قاعدة بيانات الاختبار
psql -U postgres -c "CREATE DATABASE whatsapp_ai_test;"

# إعداد متغيرات البيئة للاختبار
cp .env .env.test
# تحرير .env.test وتغيير DATABASE_URL
```

### تشغيل الاختبارات
```bash
# اختبارات Backend
cd backend
pytest tests/ -v

# اختبارات Frontend
cd packages/frontend
npm test
# أو
yarn test
```

## 🚀 إعداد بيئة الإنتاج

### متطلبات الإنتاج
- **Server**: Ubuntu 20.04+ أو CentOS 8+
- **RAM**: 4GB+ (8GB موصى بها)
- **Storage**: 50GB+ SSD
- **Domain**: مع SSL certificate

### إعداد الخادم
```bash
# تحديث النظام
sudo apt update && sudo apt upgrade -y

# تثبيت Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# تثبيت Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# إعادة تسجيل الدخول
logout
```

### نشر المشروع
```bash
# استنساخ المشروع
git clone https://github.com/your-username/saas-whatsapp-ai.git
cd saas-whatsapp-ai

# إعداد متغيرات الإنتاج
cp .env.production .env
# تحرير .env بالقيم الصحيحة

# بناء ونشر المشروع
docker-compose -f docker-compose.prod.yml up -d

# تشغيل المهاجرات
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head
```

### إعداد Nginx (Reverse Proxy)
```nginx
# /etc/nginx/sites-available/whatsapp-ai
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /path/to/certificate.crt;
    ssl_certificate_key /path/to/private.key;

    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Backend API
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # WebSocket support
    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## ✅ التحقق من التثبيت

### نقاط التحقق الأساسية

1. **Backend API**:
   ```bash
   curl http://localhost:8000/health
   # Expected: {"status": "healthy"}
   ```

2. **Frontend**:
   - افتح المتصفح على `http://localhost:3000`
   - يجب أن تظهر صفحة تسجيل الدخول

3. **قاعدة البيانات**:
   ```bash
   # التحقق من الجداول
   cd backend
   python check_tables.py
   ```

4. **Redis**:
   ```bash
   redis-cli ping
   # Expected: PONG
   ```

5. **API Documentation**:
   - افتح `http://localhost:8000/docs`
   - يجب أن تظهر واجهة Swagger

### سكريبت التحقق الشامل
```bash
# تشغيل سكريبت التحقق
python scripts/health_check.py

# أو
make health-check
```

## 🚨 المشاكل الشائعة

### مشكلة: فشل الاتصال بقاعدة البيانات
**الأعراض**: `connection refused` أو `database does not exist`

**الحلول**:
```bash
# التحقق من تشغيل PostgreSQL
sudo systemctl status postgresql

# إعادة تشغيل الخدمة
sudo systemctl restart postgresql

# التحقق من متغيرات البيئة
echo $DATABASE_URL

# إنشاء قاعدة البيانات يدوياً
psql -U postgres -c "CREATE DATABASE whatsapp_ai;"
```

### مشكلة: خطأ في تثبيت Python packages
**الأعراض**: `pip install` يفشل

**الحلول**:
```bash
# تحديث pip
pip install --upgrade pip

# تثبيت build tools
# Ubuntu/Debian
sudo apt-get install python3-dev build-essential

# CentOS/RHEL
sudo yum install python3-devel gcc

# إعادة تثبيت التبعيات
pip install -r requirements.txt --no-cache-dir
```

### مشكلة: Frontend لا يتصل بـ Backend
**الأعراض**: API calls تفشل

**الحلول**:
```bash
# التحقق من متغيرات البيئة في Frontend
cat packages/frontend/.env.local

# يجب أن تحتوي على:
NEXT_PUBLIC_API_URL=http://localhost:8000

# إعادة تشغيل Frontend
cd packages/frontend
npm run dev
```

### مشكلة: Docker containers لا تعمل
**الأعراض**: `docker-compose up` يفشل

**الحلول**:
```bash
# التحقق من logs
docker-compose logs

# إعادة بناء الصور
docker-compose build --no-cache

# تنظيف Docker
docker system prune -a

# إعادة تشغيل Docker service
sudo systemctl restart docker
```

### مشكلة: OpenAI API لا يعمل
**الأعراض**: AI responses تفشل

**الحلول**:
```bash
# التحقق من API key
echo $OPENAI_API_KEY

# اختبار API key
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
     https://api.openai.com/v1/models

# التحقق من الرصيد
# زيارة https://platform.openai.com/usage
```

## 📞 الحصول على المساعدة

إذا واجهت مشاكل لم تُذكر هنا:

1. **تحقق من [استكشاف الأخطاء](../ops/TROUBLESHOOTING.md)**
2. **ابحث في [GitHub Issues](https://github.com/your-repo/issues)**
3. **أنشئ issue جديد مع تفاصيل المشكلة**
4. **راسلنا على**: support@yourplatform.com

---

**التالي**: [إعداد متغيرات البيئة](ENVIRONMENT.md)