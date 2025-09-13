import { NextRequest, NextResponse } from 'next/server'
import Stripe from 'stripe'

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2025-08-27.basil',
})

// الحصول على معلومات الاشتراك
export async function GET(request: NextRequest) {
  try {
    // في التطبيق الحقيقي، يجب الحصول على معرف المستخدم من الجلسة
    const userEmail = 'user@example.com' // استبدل بالطريقة الفعلية

    // البحث عن العميل
    const customers = await stripe.customers.list({
      email: userEmail,
      limit: 1,
    })

    if (customers.data.length === 0) {
      return NextResponse.json({ subscription: null })
    }

    const customer = customers.data[0]

    // الحصول على الاشتراكات النشطة
    const subscriptions = await stripe.subscriptions.list({
      customer: customer.id,
      status: 'all',
      limit: 1,
    })

    if (subscriptions.data.length === 0) {
      return NextResponse.json({ subscription: null })
    }

    const subscription = subscriptions.data[0]
    const price = subscription.items.data[0]?.price

    // تحديد اسم الخطة بناءً على معرف السعر
    const getPlanName = (priceId: string) => {
      const planMap: Record<string, string> = {
        'price_starter_monthly': 'المبتدئ - شهري',
        'price_starter_yearly': 'المبتدئ - سنوي',
        'price_professional_monthly': 'المحترف - شهري',
        'price_professional_yearly': 'المحترف - سنوي',
        'price_enterprise_monthly': 'المؤسسات - شهري',
        'price_enterprise_yearly': 'المؤسسات - سنوي',
      }
      return planMap[priceId] || 'خطة غير معروفة'
    }

    const subscriptionData = {
      id: subscription.id,
      status: subscription.status,
      plan: getPlanName(price?.id || ''),
      amount: price ? price.unit_amount! / 100 : 0, // تحويل من cents إلى dollars
      currency: price?.currency || 'usd',
      current_period_end: (subscription as Stripe.Subscription & { current_period_end?: number }).current_period_end,
      cancel_at_period_end: (subscription as Stripe.Subscription & { cancel_at_period_end?: boolean }).cancel_at_period_end,
      trial_end: (subscription as Stripe.Subscription & { trial_end?: number }).trial_end,
    }

    return NextResponse.json({ subscription: subscriptionData })
  } catch (error) {
    console.error('Error fetching subscription:', error)
    return NextResponse.json(
      { error: 'فشل في جلب معلومات الاشتراك' },
      { status: 500 }
    )
  }
}

// إلغاء الاشتراك
export async function DELETE(request: NextRequest) {
  try {
    const { subscriptionId } = await request.json()

    if (!subscriptionId) {
      return NextResponse.json(
        { error: 'معرف الاشتراك مطلوب' },
        { status: 400 }
      )
    }

    // إلغاء الاشتراك في نهاية الفترة الحالية
    const subscription = await stripe.subscriptions.update(subscriptionId, {
      cancel_at_period_end: true,
    })

    return NextResponse.json({ 
      success: true,
      subscription: {
        id: subscription.id,
        cancel_at_period_end: subscription.cancel_at_period_end,
      }
    })
  } catch (error) {
    console.error('Error canceling subscription:', error)
    return NextResponse.json(
      { error: 'فشل في إلغاء الاشتراك' },
      { status: 500 }
    )
  }
}

// استئناف الاشتراك
export async function PATCH(request: NextRequest) {
  try {
    const { subscriptionId, action } = await request.json()

    if (!subscriptionId || !action) {
      return NextResponse.json(
        { error: 'معرف الاشتراك والإجراء مطلوبان' },
        { status: 400 }
      )
    }

    let subscription

    if (action === 'resume') {
      // استئناف الاشتراك
      subscription = await stripe.subscriptions.update(subscriptionId, {
        cancel_at_period_end: false,
      })
    } else if (action === 'cancel_immediately') {
      // إلغاء فوري
      subscription = await stripe.subscriptions.cancel(subscriptionId)
    } else {
      return NextResponse.json(
        { error: 'إجراء غير صحيح' },
        { status: 400 }
      )
    }

    return NextResponse.json({ 
      success: true,
      subscription: {
        id: subscription.id,
        status: subscription.status,
        cancel_at_period_end: subscription.cancel_at_period_end,
      }
    })
  } catch (error) {
    console.error('Error updating subscription:', error)
    return NextResponse.json(
      { error: 'فشل في تحديث الاشتراك' },
      { status: 500 }
    )
  }
}