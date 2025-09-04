# SaaS AI WhatsApp - نظام الفوترة

نظام فوترة متكامل مع Stripe لمنصة SaaS AI WhatsApp، يدعم الاشتراكات الشهرية والسنوية مع إدارة طرق الدفع.

## المميزات

- ✅ خطط اشتراك متعددة (المبتدئ، المحترف، المؤسسات)
- ✅ دعم الفوترة الشهرية والسنوية
- ✅ إدارة طرق الدفع
- ✅ فترة تجريبية مجانية
- ✅ إلغاء واستئناف الاشتراكات
- ✅ Webhooks للتحديثات الفورية
- ✅ واجهة مستخدم عربية
- ✅ تصميم متجاوب

## التقنيات المستخدمة

- **Frontend**: Next.js 14, React, TypeScript
- **UI**: Tailwind CSS, Radix UI
- **الدفع**: Stripe
- **التصميم**: shadcn/ui components

## التثبيت والإعداد

### 1. تثبيت المتطلبات

```bash
npm install
```

### 2. إعداد متغيرات البيئة

قم بتحديث ملف `.env.local` بمفاتيح Stripe الخاصة بك:

```env
STRIPE_PUBLISHABLE_KEY=pk_test_your_publishable_key_here
STRIPE_SECRET_KEY=sk_test_your_secret_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here
```

### 3. تشغيل التطبيق

```bash
npm run dev
```

افتح [http://localhost:3000](http://localhost:3000) في المتصفح.

## هيكل المشروع

```
src/
├── app/
│   ├── api/billing/          # API routes للفوترة
│   │   ├── create-subscription/
│   │   ├── payment-methods/
│   │   ├── subscription/
│   │   └── webhook/
│   ├── billing/              # صفحة الفوترة الرئيسية
│   └── globals.css
├── components/
│   ├── billing/              # مكونات الفوترة
│   │   ├── AddPaymentMethod.tsx
│   │   ├── PaymentForm.tsx
│   │   ├── PricingPlans.tsx
│   │   └── StripeProvider.tsx
│   └── ui/                   # مكونات UI الأساسية
└── lib/
    └── utils.ts              # دوال مساعدة
```

## إعداد Stripe

### إنشاء المنتجات والأسعار:

1. **خطة المبتدئ**: $29/شهر، $290/سنة
2. **خطة المحترف**: $79/شهر، $790/سنة  
3. **خطة المؤسسات**: $199/شهر، $1990/سنة

### إعداد Webhooks:

أضف endpoint: `http://localhost:3000/api/billing/webhook`

الأحداث المطلوبة:
- `customer.subscription.created`
- `customer.subscription.updated`
- `customer.subscription.deleted`
- `invoice.payment_succeeded`
- `invoice.payment_failed`
- `customer.subscription.trial_will_end`

## API Routes

- **POST** `/api/billing/create-subscription` - إنشاء اشتراك
- **GET/POST/DELETE** `/api/billing/payment-methods` - إدارة طرق الدفع
- **GET/DELETE/PATCH** `/api/billing/subscription` - إدارة الاشتراك
- **POST** `/api/billing/webhook` - معالجة Stripe webhooks

## النشر

```bash
npm run build
vercel --prod
```

**ملاحظة**: تأكد من اختبار جميع الوظائف في بيئة الاختبار قبل النشر.
