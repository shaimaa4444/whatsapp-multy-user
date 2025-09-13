import { NextRequest, NextResponse } from 'next/server'
import Stripe from 'stripe'
import { headers } from 'next/headers'

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2025-08-27.basil',
})

const webhookSecret = process.env.STRIPE_WEBHOOK_SECRET!

export async function POST(request: NextRequest) {
  try {
    const body = await request.text()
    const headersList = await headers()
    const signature = headersList.get('stripe-signature')

    if (!signature) {
      return NextResponse.json(
        { error: 'Missing stripe-signature header' },
        { status: 400 }
      )
    }

    let event: Stripe.Event

    try {
      event = stripe.webhooks.constructEvent(body, signature, webhookSecret)
    } catch (err) {
      console.error('Webhook signature verification failed:', err)
      return NextResponse.json(
        { error: 'Invalid signature' },
        { status: 400 }
      )
    }

    // معالجة الأحداث المختلفة
    switch (event.type) {
      case 'customer.subscription.created':
        await handleSubscriptionCreated(event.data.object as Stripe.Subscription)
        break

      case 'customer.subscription.updated':
        await handleSubscriptionUpdated(event.data.object as Stripe.Subscription)
        break

      case 'customer.subscription.deleted':
        await handleSubscriptionDeleted(event.data.object as Stripe.Subscription)
        break

      case 'invoice.payment_succeeded':
        await handlePaymentSucceeded(event.data.object as Stripe.Invoice)
        break

      case 'invoice.payment_failed':
        await handlePaymentFailed(event.data.object as Stripe.Invoice)
        break

      case 'customer.subscription.trial_will_end':
        await handleTrialWillEnd(event.data.object as Stripe.Subscription)
        break

      default:
        console.log(`Unhandled event type: ${event.type}`)
    }

    return NextResponse.json({ received: true })
  } catch (error) {
    console.error('Webhook error:', error)
    return NextResponse.json(
      { error: 'Webhook handler failed' },
      { status: 500 }
    )
  }
}

// معالجة إنشاء اشتراك جديد
async function handleSubscriptionCreated(subscription: Stripe.Subscription) {
  console.log('Subscription created:', subscription.id)
  
  // هنا يمكنك إضافة منطق لحفظ الاشتراك في قاعدة البيانات
  // مثال:
  // await database.subscriptions.create({
  //   stripeSubscriptionId: subscription.id,
  //   customerId: subscription.customer,
  //   status: subscription.status,
  //   currentPeriodEnd: new Date(subscription.current_period_end * 1000),
  //   // ... المزيد من الحقول
  // })
  
  // إرسال بريد إلكتروني ترحيبي
  // await sendWelcomeEmail(subscription.customer)
}

// معالجة تحديث الاشتراك
async function handleSubscriptionUpdated(subscription: Stripe.Subscription) {
  console.log('Subscription updated:', subscription.id)
  
  // تحديث بيانات الاشتراك في قاعدة البيانات
  // await database.subscriptions.update({
  //   where: { stripeSubscriptionId: subscription.id },
  //   data: {
  //     status: subscription.status,
  //     currentPeriodEnd: new Date(subscription.current_period_end * 1000),
  //     cancelAtPeriodEnd: subscription.cancel_at_period_end,
  //   }
  // })
}

// معالجة حذف الاشتراك
async function handleSubscriptionDeleted(subscription: Stripe.Subscription) {
  console.log('Subscription deleted:', subscription.id)
  
  // تحديث حالة الاشتراك في قاعدة البيانات
  // await database.subscriptions.update({
  //   where: { stripeSubscriptionId: subscription.id },
  //   data: {
  //     status: 'canceled',
  //     canceledAt: new Date(),
  //   }
  // })
  
  // إرسال بريد إلكتروني تأكيد الإلغاء
  // await sendCancellationEmail(subscription.customer)
}

// معالجة نجاح الدفع
async function handlePaymentSucceeded(invoice: Stripe.Invoice) {
  console.log('Payment succeeded for invoice:', invoice.id)
  
  if ((invoice as Stripe.Invoice & { subscription?: string }).subscription) {
    // تحديث حالة الدفع في قاعدة البيانات
    // await database.payments.create({
    //   stripeInvoiceId: invoice.id,
    //   subscriptionId: (invoice as Stripe.Invoice & { subscription?: string }).subscription,
    //   amount: invoice.amount_paid,
    //   currency: invoice.currency,
    //   status: 'paid',
    //   paidAt: new Date(invoice.status_transitions.paid_at! * 1000),
    // })
    
    // إرسال إيصال الدفع
    // await sendPaymentReceiptEmail(invoice)
  }
}

// معالجة فشل الدفع
async function handlePaymentFailed(invoice: Stripe.Invoice) {
  console.log('Payment failed for invoice:', invoice.id)
  
  if ((invoice as Stripe.Invoice & { subscription?: string }).subscription) {
    // تسجيل فشل الدفع
    // await database.payments.create({
    //   stripeInvoiceId: invoice.id,
    //   subscriptionId: (invoice as Stripe.Invoice & { subscription?: string }).subscription,
    //   amount: invoice.amount_due,
    //   currency: invoice.currency,
    //   status: 'failed',
    //   failedAt: new Date(),
    // })
    
    // إرسال تنبيه فشل الدفع
    // await sendPaymentFailedEmail(invoice)
    
    // إرسال تنبيه للإدارة
    // await notifyAdminPaymentFailed(invoice)
  }
}

// معالجة انتهاء الفترة التجريبية قريباً
async function handleTrialWillEnd(subscription: Stripe.Subscription) {
  console.log('Trial will end for subscription:', subscription.id)
  
  // إرسال تذكير بانتهاء الفترة التجريبية
  // await sendTrialEndingEmail(subscription)
  
  // تحديث حالة المستخدم
  // await database.users.update({
  //   where: { stripeCustomerId: subscription.customer },
  //   data: {
  //     trialEndingNotified: true,
  //   }
  // })
}