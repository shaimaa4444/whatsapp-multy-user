# إعداد نظام الفوترة مع Stripe

## المتطلبات الأساسية

1. حساب Stripe (يمكن إنشاؤه مجاناً من [stripe.com](https://stripe.com))
2. Node.js 18+ مثبت على النظام
3. npm أو yarn لإدارة الحزم

## خطوات الإعداد

### 1. إعداد حساب Stripe

1. قم بإنشاء حساب على [Stripe Dashboard](https://dashboard.stripe.com)
2. انتقل إلى قسم "Developers" > "API keys"
3. انسخ المفاتيح التالية:
   - **Publishable key** (يبدأ بـ `pk_test_`)
   - **Secret key** (يبدأ بـ `sk_test_`)

### 2. إعداد المنتجات والأسعار

1. في Stripe Dashboard، انتقل إلى "Products"
2. أنشئ المنتجات التالية:

#### خطة المبتدئين (Starter)
- **اسم المنتج**: Starter Plan
- **السعر الشهري**: $29
- **السعر السنوي**: $290 (خصم 17%)
- **المعرف**: `starter`

#### خطة المحترفين (Professional)
- **اسم المنتج**: Professional Plan
- **السعر الشهري**: $99
- **السعر السنوي**: $990 (خصم 17%)
- **المعرف**: `professional`

#### خطة المؤسسات (Enterprise)
- **اسم المنتج**: Enterprise Plan
- **السعر الشهري**: $299
- **السعر السنوي**: $2990 (خصم 17%)
- **المعرف**: `enterprise`

### 3. إعداد Webhooks

1. في Stripe Dashboard، انتقل إلى "Developers" > "Webhooks"
2. اضغط "Add endpoint"
3. أدخل URL: `https://yourdomain.com/api/billing/webhook`
4. اختر الأحداث التالية:
   - `customer.subscription.created`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
   - `invoice.payment_succeeded`
   - `invoice.payment_failed`
   - `customer.subscription.trial_will_end`
5. احفظ وانسخ **Webhook signing secret** (يبدأ بـ `whsec_`)

### 4. تحديث متغيرات البيئة

قم بتحديث ملف `.env.local` بالقيم الصحيحة:

```env
# Stripe Configuration
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_your_actual_publishable_key
STRIPE_SECRET_KEY=sk_test_your_actual_secret_key
STRIPE_WEBHOOK_SECRET=whsec_your_actual_webhook_secret
```

### 5. تحديث معرفات الأسعار

في ملف `src/app/api/billing/create-subscription/route.ts`، قم بتحديث معرفات الأسعار:

```typescript
const priceIds = {
  starter: {
    monthly: 'price_your_starter_monthly_price_id',
    yearly: 'price_your_starter_yearly_price_id',
  },
  professional: {
    monthly: 'price_your_professional_monthly_price_id',
    yearly: 'price_your_professional_yearly_price_id',
  },
  enterprise: {
    monthly: 'price_your_enterprise_monthly_price_id',
    yearly: 'price_your_enterprise_yearly_price_id',
  },
};
```

## تشغيل النظام

### 1. تثبيت التبعيات

```bash
npm install
# أو
yarn install
```

### 2. تشغيل الخادم المحلي

```bash
npm run dev
# أو
yarn dev
```

### 3. اختبار النظام

1. انتقل إلى `http://localhost:3000/dashboard/billing`
2. جرب إضافة طريقة دفع جديدة
3. جرب ترقية الخطة
4. استخدم بطاقات Stripe الاختبارية:
   - **نجح الدفع**: `4242 4242 4242 4242`
   - **فشل الدفع**: `4000 0000 0000 0002`
   - **يتطلب 3D Secure**: `4000 0025 0000 3155`

## الميزات المتاحة

### ✅ المكتملة
- عرض الخطة الحالية والاستخدام
- إدارة طرق الدفع (إضافة، حذف، تعديل)
- ترقية/تغيير الخطة
- عرض تاريخ الفواتير
- معالجة المدفوعات بأمان
- Webhooks للتحديثات التلقائية

### 🔄 قيد التطوير
- تكامل قاعدة البيانات
- إشعارات البريد الإلكتروني
- تقارير الاستخدام التفصيلية
- خصومات وعروض ترويجية

## الأمان

- جميع المدفوعات تتم عبر Stripe بشكل آمن
- لا يتم تخزين بيانات البطاقات الائتمانية على الخادم
- التحقق من Webhooks باستخدام التوقيعات
- تشفير جميع البيانات الحساسة

## الدعم

للحصول على المساعدة:
1. راجع [وثائق Stripe](https://stripe.com/docs)
2. تحقق من [أمثلة Stripe](https://github.com/stripe-samples)
3. استخدم [Stripe CLI](https://stripe.com/docs/stripe-cli) للاختبار المحلي

## ملاحظات مهمة

- استخدم مفاتيح الاختبار فقط في بيئة التطوير
- قم بتفعيل مفاتيح الإنتاج عند النشر
- راجع قوانين الضرائب في منطقتك
- تأكد من الامتثال لقوانين حماية البيانات (GDPR, etc.)