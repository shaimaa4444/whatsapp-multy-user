# SaaS WhatsApp AI Platform

## نظرة عامة
منصة SaaS متكاملة لإدارة رسائل WhatsApp باستخدام الذكاء الاصطناعي. تدعم المنصة عدة نماذج AI (OpenAI, Anthropic, Google Gemini) مع نظام مراقبة وأمان متقدم.

## الميزات الرئيسية
- 🤖 **تكامل AI متعدد**: دعم OpenAI، Anthropic، Google Gemini
- 📱 **WhatsApp Business API**: تكامل كامل مع WhatsApp
- 🔐 **أمان متقدم**: JWT، تشفير، rate limiting
- 📊 **مراقبة شاملة**: Prometheus، Grafana، ELK Stack
- 🚀 **قابلية التوسع**: Auto-scaling، Load balancing
- 💾 **نسخ احتياطي**: نظام backup واستعادة تلقائي
- 🔄 **CI/CD**: نشر تلقائي مع GitHub Actions

## البنية التقنية

### الخدمات الأساسية
- **Backend**: FastAPI (Python) - API الرئيسي مع تكامل AI/ML
- **Frontend Billing**: Next.js 15 + React 19 - واجهة إدارة الفواتير والاشتراكات
- **Database**: PostgreSQL 15 - قاعدة البيانات الرئيسية
- **Cache**: Redis 7 - إدارة الجلسات والتخزين المؤقت
- **AI Integration**: OpenAI + LangChain + ChromaDB - معالجة الذكاء الاصطناعي
- **WhatsApp Integration**: مدمج في Python Backend
- **File Storage**: MinIO - تخزين الملفات والوسائط

### قواعد البيانات والتخزين
- **PostgreSQL**: قاعدة البيانات الرئيسية
- **Redis**: Cache وSession management
- **MinIO**: تخزين الملفات والوسائط (S3-compatible)
- **Elasticsearch**: فهرسة وبحث البيانات

### المراقبة والتحليل
- **Prometheus**: جمع المقاييس
- **Grafana**: لوحات المراقبة
- **Elasticsearch + Kibana**: تحليل السجلات
- **Flower**: مراقبة Celery tasks
- **Redis Commander**: إدارة Redis
- **Adminer**: إدارة قاعدة البيانات

## متطلبات النظام

### للتطوير المحلي
- Docker & Docker Compose
- Python 3.11+
- PostgreSQL 15+ (أو Supabase)
- Redis 7+
- Git

### للإنتاج
- Kubernetes cluster
- 4+ CPU cores
- 8GB+ RAM
- 100GB+ storage
- SSL certificates

## التثبيت والتشغيل

### 1. التطوير المحلي

```bash
# استنساخ المشروع
git clone <repository-url>
cd "SaaS AI Whatsapp"

# إعداد متغيرات البيئة للـ Backend
cp backend/.env.example backend/.env
# قم بتحرير backend/.env وإضافة API keys الخاصة بك

# تشغيل الخدمات من مجلد backend
cd backend
docker-compose up -d

# تشغيل migrations
docker-compose exec backend python -m alembic upgrade head

# إنشاء مستخدم admin
docker-compose exec backend python scripts/create_admin.py

# تشغيل Frontend Billing (في terminal منفصل)
cd ../frontend-billing
npm install
npm run dev
```

### 2. النشر على VMware Ubuntu 22.04

#### المتطلبات الأساسية
- VMware Workstation/ESXi
- Ubuntu 22.04 LTS
- 4GB+ RAM
- 50GB+ Storage
- اتصال إنترنت

#### خطوات التثبيت

```bash
# 1. تحديث النظام
sudo apt update && sudo apt upgrade -y

# 2. تثبيت Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# 3. تثبيت Docker Compose
sudo apt install docker-compose-plugin -y

# 4. تثبيت Git
sudo apt install git -y

# 5. استنساخ المشروع
git clone <repository-url>
cd "SaaS AI Whatsapp"

# 6. إعداد متغيرات البيئة
cp backend/.env.example backend/.env
nano backend/.env  # تحرير الملف وإضافة القيم المطلوبة

# 7. تشغيل المشروع
cd backend
sudo docker compose up -d --build

# 8. التحقق من حالة الخدمات
sudo docker compose ps

# 9. عرض السجلات
sudo docker compose logs -f
```

#### إعداد Firewall

```bash
# فتح المنافذ المطلوبة
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 3000/tcp  # Frontend Billing
sudo ufw allow 8000/tcp  # Backend API
sudo ufw allow 3001/tcp  # Grafana
sudo ufw allow 9090/tcp  # Prometheus
sudo ufw enable
```

### 3. الإنتاج مع Docker

```bash
# تشغيل في بيئة الإنتاج من مجلد backend
cd backend
docker compose up -d --build

# مراقبة السجلات
docker compose logs -f
```

## إعداد متغيرات البيئة

### متغيرات أساسية
```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/saas_whatsapp
REDIS_URL=redis://localhost:6379

# Security
JWT_SECRET=your-jwt-secret-key
ENCRYPTION_KEY=your-encryption-key

# WhatsApp
WHATSAPP_API_TOKEN=your-whatsapp-token
WEBHOOK_SECRET=your-webhook-secret

# AI APIs
OPENAI_API_KEY=your-openai-key
ANTHROPIC_API_KEY=your-anthropic-key
GEMINI_API_KEY=your-gemini-key

# AWS S3
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
S3_BUCKET_NAME=your-bucket-name

# Email
SMTP_HOST=smtp.gmail.com
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

## استخدام النظام

### 1. إعداد WhatsApp Business
1. إنشاء حساب WhatsApp Business
2. الحصول على API token
3. إعداد webhook URL
4. تفعيل الرسائل الواردة

### 2. إعداد AI Models
```python
# في لوحة الإدارة
# إضافة نماذج AI
ai_models = {
    "gpt-4": {
        "provider": "openai",
        "max_tokens": 4000,
        "temperature": 0.7
    },
    "claude-3": {
        "provider": "anthropic",
        "max_tokens": 4000,
        "temperature": 0.7
    }
}
```

### 3. إدارة المستخدمين
```bash
# إنشاء مستخدم جديد
python scripts/create_user.py --email user@example.com --role admin

# تفعيل/إلغاء تفعيل مستخدم
python scripts/manage_user.py --email user@example.com --action activate
```

## المراقبة والصيانة

### لوحات المراقبة
- **Grafana**: http://localhost:3001 (admin/admin)
- **Prometheus**: http://localhost:9090
- **Kibana**: http://localhost:5601
- **Flower**: http://localhost:5555 (مراقبة Celery)
- **Redis Commander**: http://localhost:8081
- **Adminer**: http://localhost:8080 (إدارة قاعدة البيانات)
- **MinIO Console**: http://localhost:9001 (إدارة الملفات)

### فحص الصحة
```bash
# فحص صحة النظام
python scripts/health_check.py

# فحص الأداء
python scripts/performance_optimizer.py --analyze

# فحص الأمان
python scripts/security_scanner.py --scan-all
```

### النسخ الاحتياطي
```bash
# إنشاء نسخة احتياطية
python scripts/backup.py --full

# استعادة من نسخة احتياطية
python scripts/restore.py --backup-id 20240101_120000

# جدولة النسخ الاحتياطي (cron)
0 2 * * * /path/to/python /path/to/scripts/backup.py --incremental
```

## الاختبارات

### تشغيل الاختبارات
```bash
# جميع الاختبارات
pytest tests/

# اختبارات الأمان
pytest tests/test_security.py -v

# اختبارات الأداء
pytest tests/test_performance.py -v

# اختبارات التكامل
pytest tests/test_comprehensive.py -v
```

### تقارير التغطية
```bash
# تشغيل مع تقرير التغطية
pytest --cov=src --cov-report=html tests/

# عرض التقرير
open htmlcov/index.html
```

## النشر والتحديث

### النشر التلقائي
```bash
# النشر للـ staging
git push origin develop

# النشر للإنتاج
git push origin main
```

### النشر اليدوي
```bash
# بناء وتشغيل
python scripts/deploy.py --environment production --version v1.2.3

# التراجع عن النشر
python scripts/deploy.py --rollback --version v1.2.2
```

## استكشاف الأخطاء

### مشاكل شائعة

#### 1. فشل الاتصال بقاعدة البيانات
```bash
# فحص حالة PostgreSQL
docker-compose exec postgres pg_isready

# فحص السجلات
docker-compose logs postgres
```

#### 2. مشاكل Redis
```bash
# فحص حالة Redis
docker-compose exec redis redis-cli ping

# مسح cache
docker-compose exec redis redis-cli FLUSHALL
```

#### 3. مشاكل AI API
```bash
# فحص API keys
python scripts/test_ai_apis.py

# فحص حدود الاستخدام
curl -H "Authorization: Bearer $OPENAI_API_KEY" https://api.openai.com/v1/usage
```

### السجلات
```bash
# عرض السجلات المباشرة
docker-compose logs -f backend

# البحث في السجلات
docker-compose logs backend | grep ERROR

# تصدير السجلات
docker-compose logs --no-color backend > backend.log
```

## الأمان

### أفضل الممارسات
1. **تحديث منتظم**: تحديث dependencies بانتظام
2. **مراجعة الأكواد**: Code review لجميع التغييرات
3. **فحص الثغرات**: استخدام security scanner
4. **تشفير البيانات**: تشفير البيانات الحساسة
5. **مراقبة الوصول**: تسجيل جميع العمليات

### إعدادات الأمان
```python
# في production.py
SECURITY_SETTINGS = {
    "RATE_LIMIT": "1000/hour",
    "MAX_LOGIN_ATTEMPTS": 5,
    "SESSION_TIMEOUT": 3600,
    "REQUIRE_2FA": True,
    "ENCRYPT_SENSITIVE_DATA": True
}
```

## الأداء والتحسين

### مراقبة الأداء
```bash
# تحليل الأداء
python scripts/performance_optimizer.py --analyze

# تحسين قاعدة البيانات
python scripts/performance_optimizer.py --optimize-db

# تحسين Cache
python scripts/performance_optimizer.py --optimize-cache
```

### نصائح التحسين
1. **Database Indexing**: إضافة indexes للاستعلامات البطيئة
2. **Caching**: استخدام Redis للبيانات المتكررة
3. **Connection Pooling**: تحسين اتصالات قاعدة البيانات
4. **Load Balancing**: توزيع الأحمال على عدة خوادم
5. **CDN**: استخدام CDN للملفات الثابتة

## المساهمة

### إرشادات المساهمة
1. Fork المشروع
2. إنشاء branch جديد (`git checkout -b feature/amazing-feature`)
3. Commit التغييرات (`git commit -m 'Add amazing feature'`)
4. Push للـ branch (`git push origin feature/amazing-feature`)
5. إنشاء Pull Request

### معايير الكود
- استخدام Black للتنسيق
- اتباع PEP 8
- إضافة tests للميزات الجديدة
- توثيق الكود

## الدعم

### الحصول على المساعدة
- 📧 Email: support@yourcompany.com
- 💬 Discord: [رابط الخادم]
- 📖 Documentation: [رابط التوثيق]
- 🐛 Issues: [رابط GitHub Issues]

### الترخيص
هذا المشروع مرخص تحت رخصة MIT - راجع ملف [LICENSE](LICENSE) للتفاصيل.

## التحديثات

### الإصدار الحالي: v1.0.0
- ✅ تكامل WhatsApp Business API
- ✅ دعم متعدد لنماذج AI
- ✅ نظام مراقبة شامل
- ✅ أمان متقدم
- ✅ نسخ احتياطي تلقائي

### الإصدارات القادمة
- 🔄 v1.1.0: دعم Telegram
- 🔄 v1.2.0: تحليلات متقدمة
- 🔄 v1.3.0: Mobile app

---

**ملاحظة**: تأكد من قراءة جميع التوثيقات قبل النشر في بيئة الإنتاج.

## 🚀 البدء السريع

### المتطلبات الأساسية

- Node.js 18+ 
- Docker & Docker Compose
- PostgreSQL 15+
- Redis 7+

### 1. استنساخ المشروع

```bash
git clone <repository-url>
cd "SaaS AI Whatsapp"
```

### 2. إعداد متغيرات البيئة

```bash
cp .env.example .env
# قم بتحرير ملف .env وإضافة القيم المطلوبة
```

### 3. تشغيل المشروع باستخدام Docker

```bash
# تشغيل جميع الخدمات
docker-compose up -d

# مراقبة السجلات
docker-compose logs -f
```

### 4. التطوير المحلي

```bash
# تثبيت التبعيات لجميع الحزم
npm install

# تشغيل جميع الخدمات في وضع التطوير
npm run dev --workspaces

# أو تشغيل خدمة محددة
npm run dev --workspace=packages/frontend
```

## 🔧 الخدمات والمنافذ

| الخدمة | المنفذ | الوصف |
|--------|--------|-------|
| Frontend Billing | 3000 | واجهة إدارة الفواتير والاشتراكات |
| Backend API | 8000 | API الخلفي الرئيسي |
| Nginx | 80/443 | خادم الويب وموزع الأحمال |
| PostgreSQL | 5432 | قاعدة البيانات الرئيسية |
| Redis | 6379 | التخزين المؤقت |
| Prometheus | 9090 | مراقبة الأداء |
| Grafana | 3001 | لوحة المراقبة |
| Elasticsearch | 9200 | محرك البحث والفهرسة |
| Kibana | 5601 | تحليل السجلات |
| MinIO | 9000 | تخزين الملفات (S3-compatible) |
| MinIO Console | 9001 | واجهة إدارة MinIO |
| Flower | 5555 | مراقبة Celery tasks |
| Redis Commander | 8081 | إدارة Redis |
| Adminer | 8080 | إدارة قاعدة البيانات |

## 📦 الحزم والتبعيات

### Frontend (Next.js)
- React 18
- Tailwind CSS
- Shadcn/ui
- Axios
- Socket.io Client

### Backend (Express.js)
- Express.js
- Prisma ORM
- JWT Authentication
- Stripe Integration
- Redis

### Gateway (WhatsApp)
- @whiskeysockets/baileys
- Socket.io
- QR Code Generation
- File Processing

### AI Services
- OpenAI API
- LangChain
- Pinecone/ChromaDB
- Google Cloud AI
- PDF/Image Processing

## 🔐 الأمان والمصادقة

- **JWT Tokens**: للمصادقة والتفويض
- **OAuth2**: تسجيل الدخول عبر Google
- **Rate Limiting**: حماية من الهجمات
- **CORS**: تكوين أمان المصادر المتقاطعة
- **Helmet**: حماية HTTP Headers

## 💳 نماذج الاشتراك

| الخطة | الرسائل الشهرية | السعر | المميزات |
|-------|-----------------|-------|----------|
| مجاني | 100 | $0 | مميزات أساسية |
| احترافي | 5,000 | $29 | AI متقدم + تحليلات |
| مؤسسي | 50,000 | $199 | مميزات كاملة + دعم |

## 🧪 الاختبار

```bash
# تشغيل جميع الاختبارات
npm test --workspaces

# اختبار حزمة محددة
npm test --workspace=packages/backend

# اختبارات التكامل
npm run test:integration
```

## 📊 المراقبة والتحليلات

- **Prometheus**: جمع المقاييس
- **Grafana**: لوحات المراقبة
- **Winston**: تسجيل الأحداث
- **Sentry**: تتبع الأخطاء

## 🚀 النشر

### Docker Production

```bash
# بناء صور الإنتاج
docker-compose -f docker-compose.prod.yml build

# نشر الإنتاج
docker-compose -f docker-compose.prod.yml up -d
```

### Kubernetes

```bash
# تطبيق ملفات Kubernetes
kubectl apply -f k8s/
```

## 🤝 المساهمة

1. Fork المشروع
2. إنشاء فرع للميزة (`git checkout -b feature/amazing-feature`)
3. Commit التغييرات (`git commit -m 'Add amazing feature'`)
4. Push للفرع (`git push origin feature/amazing-feature`)
5. فتح Pull Request

## 📄 الترخيص

هذا المشروع مرخص تحت رخصة MIT - راجع ملف [LICENSE](LICENSE) للتفاصيل.

## 📞 الدعم

- 📧 البريد الإلكتروني: support@yourapp.com
- 💬 Discord: [رابط الخادم]
- 📖 التوثيق: [رابط التوثيق]

---

**تم تطويره بـ ❤️ للمجتمع العربي**