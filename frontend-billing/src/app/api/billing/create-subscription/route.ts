import { NextRequest, NextResponse } from 'next/server'
import Stripe from 'stripe'

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2025-08-27.basil',
})

// تعريف معرفات الأسعار - يجب تحديثها بالقيم الفعلية من Stripe Dashboard
const PRICE_IDS = {
  price_starter_monthly: 'price_1234567890', // استبدل بالمعرف الفعلي
  price_starter_yearly: 'price_1234567891',
  price_professional_monthly: 'price_1234567892',
  price_professional_yearly: 'price_1234567893',
  price_enterprise_monthly: 'price_1234567894',
  price_enterprise_yearly: 'price_1234567895',
}

export async function POST(request: NextRequest) {
  try {
    const { priceId } = await request.json()

    if (!priceId || !Object.values(PRICE_IDS).includes(priceId)) {
      return NextResponse.json(
        { error: 'معرف السعر غير صحيح' },
        { status: 400 }
      )
    }

    // في التطبيق الحقيقي، يجب الحصول على معرف المستخدم من الجلسة أو JWT
    const userId = 'user_123' // استبدل بالطريقة الفعلية للحصول على معرف المستخدم
    const userEmail = 'user@example.com' // استبدل بالبريد الإلكتروني الفعلي

    // البحث عن عميل موجود أو إنشاء عميل جديد
    let customer
    const existingCustomers = await stripe.customers.list({
      email: userEmail,
      limit: 1,
    })

    if (existingCustomers.data.length > 0) {
      customer = existingCustomers.data[0]
    } else {
      customer = await stripe.customers.create({
        email: userEmail,
        metadata: {
          userId: userId,
        },
      })
    }

    // إنشاء الاشتراك
    const subscription = await stripe.subscriptions.create({
      customer: customer.id,
      items: [{ price: priceId }],
      payment_behavior: 'default_incomplete',
      payment_settings: { save_default_payment_method: 'on_subscription' },
      expand: ['latest_invoice.payment_intent'],
      trial_period_days: 14, // فترة تجريبية 14 يوم
    })

    const invoice = subscription.latest_invoice as Stripe.Invoice & {
      payment_intent?: string | Stripe.PaymentIntent
    }
    
    // التحقق من وجود payment_intent
    if (typeof invoice.payment_intent === 'string') {
      // إذا كان payment_intent مجرد string، نحتاج لجلب البيانات الكاملة
      const paymentIntent = await stripe.paymentIntents.retrieve(invoice.payment_intent)
      return NextResponse.json({
        subscriptionId: subscription.id,
        clientSecret: paymentIntent.client_secret,
      })
    } else if (invoice.payment_intent && typeof invoice.payment_intent === 'object') {
      // إذا كان payment_intent object كامل
      const paymentIntent = invoice.payment_intent as Stripe.PaymentIntent
      return NextResponse.json({
        subscriptionId: subscription.id,
        clientSecret: paymentIntent.client_secret,
      })
    } else {
      // في حالة عدم وجود payment_intent
      return NextResponse.json({
        subscriptionId: subscription.id,
        clientSecret: null,
      })
    }
  } catch (error) {
    console.error('Error creating subscription:', error)
    return NextResponse.json(
      { error: 'فشل في إنشاء الاشتراك' },
      { status: 500 }
    )
  }
}