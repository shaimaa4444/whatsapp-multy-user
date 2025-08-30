# 🚀 SaaS AI WhatsApp Platform

منصة SaaS شاملة تدمج قدرات الذكاء الاصطناعي مع رسائل WhatsApp للشركات والأعمال.

## ✨ المميزات الرئيسية

- 🤖 **معالجة الرسائل بالذكاء الاصطناعي**: تحليل وفهم الرسائل النصية والصوتية والصور
- 📱 **تكامل WhatsApp**: دعم WhatsApp Cloud API و Baileys
- 🏢 **بنية متعددة المستأجرين**: دعم عدة عملاء في نفس المنصة
- 💳 **إدارة الاشتراكات**: تكامل مع Stripe و PayPal
- 📊 **تحليلات فورية**: مراقبة الأداء والإحصائيات
- 🔍 **محرك RAG**: البحث الذكي في المستندات
- 🎯 **معالجة الوسائط**: OCR للصور و STT للصوت
- 🔒 **أمان متقدم**: JWT، OAuth2، وتشفير البيانات

## 🏗️ هيكل المشروع (Mono-repo)

```
📦 SaaS AI WhatsApp/
├── 📁 packages/
│   ├── 🌐 frontend/          # واجهة المستخدم (Next.js)
│   ├── ⚙️ backend/           # API الخلفي (Express.js)
│   ├── 📱 gateway/           # بوابة WhatsApp (Baileys/Cloud API)
│   ├── 🧠 ai-services/       # خدمات الذكاء الاصطناعي
│   └── 🔗 shared/           # المكونات المشتركة
├── 🐳 docker-compose.yml    # إعداد Docker
├── 🔧 .env.example         # متغيرات البيئة
├── 📋 package.json         # إعدادات Workspace
└── 📖 README.md            # هذا الملف
```

## التقنيات المستخدمة 🛠️

### Backend
- **Node.js** - بيئة التشغيل
- **Express.js** - إطار عمل الويب
- **Baileys** - مكتبة WhatsApp
- **PostgreSQL** - قاعدة البيانات الرئيسية
- **Redis** - التخزين المؤقت
- **JWT** - المصادقة
- **Stripe** - معالجة المدفوعات

### AI & ML
- **OpenAI API** - نماذج اللغة
- **LangChain** - إطار عمل AI
- **Pinecone** - قاعدة بيانات المتجهات
- **Tesseract** - تحليل النصوص من الصور

### Frontend
- **React.js** - مكتبة واجهة المستخدم
- **Next.js** - إطار عمل React
- **Tailwind CSS** - تنسيق الواجهة
- **Socket.io** - التواصل في الوقت الفعلي

### DevOps
- **Docker** - الحاويات
- **Kubernetes** - إدارة الحاويات
- **GitHub Actions** - CI/CD
- **Prometheus** - المراقبة
- **Grafana** - لوحات المراقبة

## متطلبات التشغيل 📋

- Node.js >= 18.0.0
- PostgreSQL >= 13
- Redis >= 6
- Docker (اختياري)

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
| Frontend | 3000 | واجهة المستخدم |
| Backend API | 5000 | API الخلفي |
| WhatsApp Gateway | 4000 | بوابة WhatsApp |
| AI Services | 6000 | خدمات الذكاء الاصطناعي |
| PostgreSQL | 5432 | قاعدة البيانات الرئيسية |
| Redis | 6379 | التخزين المؤقت |
| Vector DB | 8000 | قاعدة البيانات الشعاعية |
| Prometheus | 9090 | مراقبة الأداء |
| Grafana | 3001 | لوحة المراقبة |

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