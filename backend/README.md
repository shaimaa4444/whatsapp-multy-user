# SaaS AI WhatsApp Backend

نظام إدارة محادثات WhatsApp بالذكاء الاصطناعي - الخادم الخلفي

## المميزات الرئيسية

- 🤖 **الذكاء الاصطناعي المتقدم**: تكامل مع OpenAI GPT-4 و LangChain
- 💬 **WhatsApp Integration**: تكامل كامل مع WhatsApp Business API
- 📊 **إدارة المحادثات**: نظام شامل لإدارة وتتبع المحادثات
- 💳 **نظام الفوترة**: تكامل مع Stripe للمدفوعات والاشتراكات
- 🔐 **الأمان**: نظام مصادقة متقدم مع JWT
- 📁 **إدارة الملفات**: رفع ومعالجة الملفات المختلفة
- 🔍 **قاعدة المعرفة**: نظام RAG للبحث الذكي
- 📈 **المراقبة**: نظام مراقبة شامل مع Prometheus و Grafana
- 🚀 **الأداء**: تحسينات الأداء مع Redis و Celery

## التقنيات المستخدمة

### Backend Framework
- **FastAPI**: إطار عمل Python حديث وسريع
- **SQLAlchemy**: ORM متقدم لقواعد البيانات
- **Alembic**: إدارة هجرة قواعد البيانات
- **Pydantic**: التحقق من صحة البيانات

### قواعد البيانات
- **PostgreSQL**: قاعدة البيانات الرئيسية
- **Redis**: التخزين المؤقت والجلسات
- **ChromaDB**: قاعدة بيانات المتجهات للـ RAG

### الذكاء الاصطناعي
- **OpenAI GPT-4**: نموذج اللغة الرئيسي
- **LangChain**: إطار عمل للتطبيقات الذكية
- **ChromaDB**: تخزين واسترجاع المتجهات

### المدفوعات والفوترة
- **Stripe**: معالجة المدفوعات والاشتراكات
- **Webhook Integration**: تحديثات فورية للمدفوعات

### المراقبة والتحليلات
- **Prometheus**: جمع المقاييس
- **Grafana**: لوحات المراقبة
- **Sentry**: تتبع الأخطاء
- **Loguru**: نظام السجلات المتقدم

### المهام الخلفية
- **Celery**: معالجة المهام غير المتزامنة
- **Redis**: وسيط الرسائل
- **Flower**: مراقبة Celery

## متطلبات النظام

- Python 3.11+
- PostgreSQL 13+
- Redis 6+
- Docker & Docker Compose (اختياري)

## التثبيت والإعداد

### 1. استنساخ المشروع

```bash
git clone <repository-url>
cd backend
```

### 2. إعداد البيئة الافتراضية

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. تثبيت المتطلبات

```bash
pip install -r requirements.txt
```

### 4. إعداد متغيرات البيئة

```bash
cp .env.example .env
```

قم بتحرير ملف `.env` وإضافة القيم المطلوبة:

```env
# Database
DATABASE_URL=postgresql://username:password@localhost:5432/saas_ai_whatsapp

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
JWT_SECRET_KEY=your-secret-key

# OpenAI
OPENAI_API_KEY=your-openai-api-key

# Stripe
STRIPE_SECRET_KEY=your-stripe-secret-key
STRIPE_PUBLISHABLE_KEY=your-stripe-publishable-key
```

### 5. إعداد قاعدة البيانات

```bash
# إنشاء قاعدة البيانات
psql -U postgres -c "CREATE DATABASE saas_ai_whatsapp;"

# تشغيل الهجرات
alembic upgrade head
```

### 6. تشغيل التطبيق

```bash
# تشغيل الخادم
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# في نافذة طرفية أخرى - تشغيل Celery Worker
celery -A app.core.celery worker --loglevel=info

# في نافذة طرفية ثالثة - تشغيل Celery Beat
celery -A app.core.celery beat --loglevel=info
```

## التشغيل باستخدام Docker

### 1. بناء وتشغيل الحاويات

```bash
# بناء وتشغيل جميع الخدمات
docker-compose up --build

# تشغيل في الخلفية
docker-compose up -d
```

### 2. تشغيل الهجرات

```bash
docker-compose exec backend alembic upgrade head
```

### 3. إنشاء مستخدم إداري

```bash
docker-compose exec backend python -m app.scripts.create_superuser
```

## الخدمات المتاحة

بعد تشغيل Docker Compose، ستكون الخدمات التالية متاحة:

- **API Backend**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Adminer (Database UI)**: http://localhost:8080
- **Redis Commander**: http://localhost:8081
- **Flower (Celery Monitor)**: http://localhost:5555
- **Grafana (Monitoring)**: http://localhost:3001
- **Prometheus (Metrics)**: http://localhost:9090
- **Kibana (Logs)**: http://localhost:5601
- **MinIO (Object Storage)**: http://localhost:9001

## هيكل المشروع

```
backend/
├── app/
│   ├── api/                 # API endpoints
│   │   ├── auth/           # Authentication
│   │   ├── users/          # User management
│   │   ├── conversations/  # Chat management
│   │   ├── messages/       # Message handling
│   │   ├── files/          # File management
│   │   ├── billing/        # Stripe integration
│   │   ├── whatsapp/       # WhatsApp integration
│   │   └── ai/             # AI services
│   ├── core/               # Core functionality
│   │   ├── config.py       # Configuration
│   │   ├── database.py     # Database setup
│   │   ├── security.py     # Security utilities
│   │   └── celery.py       # Celery configuration
│   ├── models/             # Database models
│   ├── schemas/            # Pydantic schemas
│   ├── services/           # Business logic
│   └── utils/              # Utility functions
├── alembic/                # Database migrations
├── tests/                  # Test files
├── docker-compose.yml      # Docker services
├── Dockerfile             # Docker image
├── requirements.txt       # Python dependencies
└── main.py               # Application entry point
```

## API Documentation

يمكن الوصول إلى وثائق API التفاعلية عبر:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## المصادقة والأمان

### JWT Tokens
- **Access Token**: صالح لمدة 30 دقيقة
- **Refresh Token**: صالح لمدة 7 أيام

### الأمان
- تشفير كلمات المرور باستخدام bcrypt
- CORS محدود للنطاقات المسموحة
- Rate limiting للحماية من الهجمات
- Security headers متقدمة

## إدارة قاعدة البيانات

### إنشاء هجرة جديدة

```bash
alembic revision --autogenerate -m "Description of changes"
```

### تطبيق الهجرات

```bash
alembic upgrade head
```

### التراجع عن هجرة

```bash
alembic downgrade -1
```

## المهام الخلفية

### تشغيل Celery Worker

```bash
celery -A app.core.celery worker --loglevel=info
```

### تشغيل Celery Beat (المجدول)

```bash
celery -A app.core.celery beat --loglevel=info
```

### مراقبة المهام

```bash
celery -A app.core.celery flower
```

## الاختبارات

### تشغيل جميع الاختبارات

```bash
pytest
```

### تشغيل اختبارات محددة

```bash
pytest tests/test_auth.py
```

### تقرير التغطية

```bash
pytest --cov=app tests/
```

## المراقبة والسجلات

### عرض السجلات

```bash
# Docker logs
docker-compose logs -f backend

# Celery logs
docker-compose logs -f celery_worker
```

### المقاييس
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3001 (admin/admin123)

## النشر في الإنتاج

### متغيرات البيئة المطلوبة

```env
ENVIRONMENT=production
DEBUG=False
SECRET_KEY=strong-production-secret
DATABASE_URL=postgresql://user:pass@prod-db:5432/db
REDIS_URL=redis://prod-redis:6379/0
```

### إعدادات الأمان

```env
SECURITY_HEADERS_ENABLED=True
CSP_ENABLED=True
HSTS_ENABLED=True
CORS_ORIGINS=https://yourdomain.com
```

## استكشاف الأخطاء

### مشاكل شائعة

1. **خطأ في الاتصال بقاعدة البيانات**
   ```bash
   # تحقق من حالة PostgreSQL
   docker-compose ps postgres
   ```

2. **خطأ في Redis**
   ```bash
   # تحقق من حالة Redis
   docker-compose ps redis
   ```

3. **مشاكل في Celery**
   ```bash
   # إعادة تشغيل Celery
   docker-compose restart celery_worker
   ```

### السجلات

```bash
# عرض سجلات التطبيق
tail -f logs/app.log

# عرض سجلات Docker
docker-compose logs -f
```

## المساهمة

1. Fork المشروع
2. إنشاء فرع للميزة الجديدة (`git checkout -b feature/AmazingFeature`)
3. Commit التغييرات (`git commit -m 'Add some AmazingFeature'`)
4. Push للفرع (`git push origin feature/AmazingFeature`)
5. فتح Pull Request

## الترخيص

هذا المشروع مرخص تحت رخصة MIT - راجع ملف [LICENSE](LICENSE) للتفاصيل.

## الدعم

للحصول على الدعم، يرجى:
- فتح issue في GitHub
- مراسلة الفريق على: support@saas-ai-whatsapp.com
- زيارة الوثائق: https://docs.saas-ai-whatsapp.com

## الإصدارات

- **v1.0.0**: الإصدار الأولي
  - نظام المصادقة والمستخدمين
  - تكامل WhatsApp الأساسي
  - الذكاء الاصطناعي الأساسي
  - نظام الفوترة

## خارطة الطريق

- [ ] تحسينات الأداء
- [ ] دعم لغات إضافية
- [ ] تكامل مع منصات أخرى
- [ ] ميزات AI متقدمة
- [ ] تطبيق الهاتف المحمول

---

**تم تطويره بـ ❤️ باستخدام FastAPI و Python**