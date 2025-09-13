# 🚀 دليل التثبيت والإعداد

> دليل شامل لتثبيت وإعداد منصة SaaS WhatsApp AI في بيئات مختلفة

## 📋 جدول المحتويات

- [المتطلبات الأساسية](#المتطلبات-الأساسية)
- [إعداد بيئة التطوير](#إعداد-بيئة-التطوير)
- [إعداد بيئة الاختبار](#إعداد-بيئة-الاختبار)
- [نشر على VMware Ubuntu 22.04](#نشر-على-vmware-ubuntu-2204)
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
| **PostgreSQL** | 15+ | البيانات الرئيسية |
| **Redis** | 7+ | Cache & Sessions |
| **MinIO** | Latest | تخزين الملفات |

### خدمات خارجية مطلوبة

- **خدمات الذكاء الاصطناعي** (واحد على الأقل):
  - OpenAI API Key
  - Anthropic Claude API Key
  - Google Gemini API Key
- **WhatsApp Business API Token**
- **SMTP Server** (للبريد الإلكتروني)

### أدوات المراقبة والتحليل

| الأداة | الغرض | المنفذ |
|--------|-------|-------|
| **Grafana** | لوحات المراقبة | 3001 |
| **Prometheus** | جمع المقاييس | 9090 |
| **Flower** | مراقبة Celery | 5555 |
| **Redis Commander** | إدارة Redis | 8081 |
| **Adminer** | إدارة قاعدة البيانات | 8080 |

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
cd frontend-billing
npm test
# أو
yarn test
```

## 🖥️ نشر على VMware Ubuntu 22.04

### متطلبات VMware

- **VMware Workstation Pro** 16+ أو **VMware vSphere**
- **Ubuntu Server 22.04 LTS** ISO
- **RAM**: 8GB+ (16GB موصى بها)
- **Storage**: 100GB+ SSD
- **CPU**: 4 cores+
- **Network**: Bridge أو NAT مع port forwarding

### إعداد الجهاز الافتراضي

#### 1. إنشاء VM جديد
```bash
# مواصفات VM موصى بها:
- OS: Ubuntu Server 22.04 LTS
- RAM: 8GB (16GB للإنتاج)
- Storage: 100GB (SSD مفضل)
- CPU: 4 cores
- Network: Bridged أو NAT
```

#### 2. تثبيت Ubuntu Server
```bash
# أثناء التثبيت:
- اختر "Ubuntu Server (minimized)"
- فعل OpenSSH Server
- اختر "Install Docker" إذا متاح
```

#### 3. إعداد الشبكة
```bash
# للحصول على IP الجهاز
ip addr show

# إعداد IP ثابت (اختياري)
sudo nano /etc/netplan/00-installer-config.yaml

# مثال على إعداد IP ثابت:
network:
  version: 2
  ethernets:
    ens33:
      dhcp4: false
      addresses: [192.168.1.100/24]
      gateway4: 192.168.1.1
      nameservers:
        addresses: [8.8.8.8, 8.8.4.4]

# تطبيق الإعدادات
sudo netplan apply
```

### إعداد البيئة على Ubuntu 22.04

#### 1. تحديث النظام
```bash
# تحديث قوائم الحزم
sudo apt update && sudo apt upgrade -y

# تثبيت الأدوات الأساسية
sudo apt install -y curl wget git vim htop unzip software-properties-common

# إعادة تشغيل إذا لزم الأمر
sudo reboot
```

#### 2. تثبيت Docker و Docker Compose
```bash
# إزالة إصدارات قديمة
sudo apt remove -y docker docker-engine docker.io containerd runc

# تثبيت Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# إضافة المستخدم لمجموعة docker
sudo usermod -aG docker $USER

# تثبيت Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# إعادة تسجيل الدخول
exit
# ثم ssh مرة أخرى
```

#### 3. تثبيت Node.js و Python
```bash
# تثبيت Node.js 18
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# تثبيت Python 3.11
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt update
sudo apt install -y python3.11 python3.11-pip python3.11-venv

# إنشاء رابط symbolic
sudo ln -sf /usr/bin/python3.11 /usr/bin/python3
sudo ln -sf /usr/bin/pip3.11 /usr/bin/pip3

# التحقق من الإصدارات
node --version  # v18.x.x
npm --version   # 9.x.x
python3 --version  # Python 3.11.x
docker --version
docker-compose --version
```

### نشر المشروع

#### 1. استنساخ المشروع
```bash
# إنشاء مجلد للمشاريع
mkdir -p ~/projects
cd ~/projects

# استنساخ المشروع
git clone https://github.com/your-username/saas-whatsapp-ai.git
cd saas-whatsapp-ai

# التحقق من الهيكل
ls -la
```

#### 2. إعداد متغيرات البيئة
```bash
# نسخ ملفات البيئة
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend-billing/.env.example frontend-billing/.env.local

# تحرير الملفات الرئيسية
nano .env
```

**محتوى ملف `.env` للإنتاج:**
```env
# بيئة التشغيل
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# قواعد البيانات
DATABASE_URL=postgresql://saas_user:secure_password@postgres:5432/saas_whatsapp
REDIS_URL=redis://redis:6379/0

# الأمان
JWT_SECRET=your-super-secure-jwt-secret-key-here
ENCRYPTION_KEY=your-32-character-encryption-key

# خدمات الذكاء الاصطناعي
OPENAI_API_KEY=your-openai-api-key
ANTHROPIC_API_KEY=your-anthropic-api-key
GOOGLE_API_KEY=your-google-api-key

# WhatsApp Business API
WHATSAPP_API_TOKEN=your-whatsapp-token
WEBHOOK_SECRET=your-webhook-secret

# البريد الإلكتروني
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=your-email@gmail.com

# تخزين الملفات
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin123
MINIO_ENDPOINT=minio:9000
MINIO_BUCKET=whatsapp-files

# المراقبة
GRAFANA_ADMIN_PASSWORD=admin123
PROMETHEUS_URL=http://prometheus:9090
GRAFANA_URL=http://grafana:3001
```

#### 3. بناء ونشر المشروع
```bash
# بناء الصور
docker-compose build

# تشغيل قواعد البيانات أولاً
docker-compose up -d postgres redis minio

# انتظار تشغيل قواعد البيانات
sleep 30

# تشغيل المهاجرات
docker-compose exec backend alembic upgrade head

# تشغيل جميع الخدمات
docker-compose up -d

# التحقق من حالة الخدمات
docker-compose ps
```

#### 4. إعداد Nginx (Reverse Proxy)
```bash
# تثبيت Nginx
sudo apt install -y nginx

# إنشاء ملف التكوين
sudo nano /etc/nginx/sites-available/whatsapp-ai
```

**محتوى ملف Nginx:**
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # Backend API
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # WebSocket support
    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
    
    # أدوات المراقبة (اختياري - للمطورين فقط)
    location /grafana/ {
        proxy_pass http://localhost:3001/;
        proxy_set_header Host $host;
    }
    
    location /flower/ {
        proxy_pass http://localhost:5555/;
        proxy_set_header Host $host;
    }
}
```

```bash
# تفعيل الموقع
sudo ln -s /etc/nginx/sites-available/whatsapp-ai /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default

# اختبار التكوين
sudo nginx -t

# إعادة تشغيل Nginx
sudo systemctl restart nginx
sudo systemctl enable nginx
```

#### 5. إعداد SSL (اختياري)
```bash
# تثبيت Certbot
sudo apt install -y certbot python3-certbot-nginx

# الحصول على شهادة SSL
sudo certbot --nginx -d your-domain.com

# تجديد تلقائي
sudo crontab -e
# إضافة السطر التالي:
0 12 * * * /usr/bin/certbot renew --quiet
```

### إعداد المراقبة والصيانة

#### 1. سكريبت النسخ الاحتياطي
```bash
# إنشاء مجلد النسخ الاحتياطية
sudo mkdir -p /backup/whatsapp-ai

# إنشاء سكريبت النسخ الاحتياطي
sudo nano /usr/local/bin/backup-whatsapp-ai.sh
```

**محتوى سكريبت النسخ الاحتياطي:**
```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backup/whatsapp-ai"
PROJECT_DIR="/home/ubuntu/projects/saas-whatsapp-ai"

# نسخ احتياطي لقاعدة البيانات
docker-compose -f $PROJECT_DIR/docker-compose.yml exec -T postgres pg_dump -U saas_user saas_whatsapp > $BACKUP_DIR/db_backup_$DATE.sql

# نسخ احتياطي للملفات
tar -czf $BACKUP_DIR/files_backup_$DATE.tar.gz -C $PROJECT_DIR .

# حذف النسخ القديمة (أكثر من 7 أيام)
find $BACKUP_DIR -name "*backup*" -mtime +7 -delete

echo "Backup completed: $DATE"
```

```bash
# جعل السكريبت قابل للتنفيذ
sudo chmod +x /usr/local/bin/backup-whatsapp-ai.sh

# إضافة مهمة cron للنسخ الاحتياطي اليومي
sudo crontab -e
# إضافة السطر التالي:
0 2 * * * /usr/local/bin/backup-whatsapp-ai.sh
```

#### 2. مراقبة الموارد
```bash
# تثبيت htop للمراقبة
sudo apt install -y htop iotop

# مراقبة استخدام Docker
docker stats

# مراقبة المساحة
df -h
du -sh ~/projects/saas-whatsapp-ai
```

### الوصول للخدمات

بعد النشر الناجح، يمكن الوصول للخدمات عبر:

- **التطبيق الرئيسي**: http://your-vm-ip أو http://your-domain.com
- **API Documentation**: http://your-vm-ip:8000/docs
- **Grafana**: http://your-vm-ip:3001 (admin/admin123)
- **Flower**: http://your-vm-ip:5555
- **Redis Commander**: http://your-vm-ip:8081
- **Adminer**: http://your-vm-ip:8080
- **MinIO Console**: http://your-vm-ip:9001 (minioadmin/minioadmin123)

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