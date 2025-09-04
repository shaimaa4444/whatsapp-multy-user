import { NextRequest, NextResponse } from 'next/server'
import Stripe from 'stripe'

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2024-12-18.acacia',
})

// الحصول على طرق الدفع
export async function GET(request: NextRequest) {
  try {
    // في التطبيق الحقيقي، يجب الحصول على معرف العميل من الجلسة
    const userEmail = 'user@example.com' // استبدل بالطريقة الفعلية

    // البحث عن العميل
    const customers = await stripe.customers.list({
      email: userEmail,
      limit: 1,
    })

    if (customers.data.length === 0) {
      return NextResponse.json({ paymentMethods: [] })
    }

    const customer = customers.data[0]

    // الحصول على طرق الدفع
    const paymentMethods = await stripe.paymentMethods.list({
      customer: customer.id,
      type: 'card',
    })

    const formattedMethods = paymentMethods.data.map((method) => ({
      id: method.id,
      brand: method.card?.brand || '',
      last4: method.card?.last4 || '',
      exp_month: method.card?.exp_month || 0,
      exp_year: method.card?.exp_year || 0,
      isDefault: customer.invoice_settings.default_payment_method === method.id,
    }))

    return NextResponse.json({ paymentMethods: formattedMethods })
  } catch (error) {
    console.error('Error fetching payment methods:', error)
    return NextResponse.json(
      { error: 'فشل في جلب طرق الدفع' },
      { status: 500 }
    )
  }
}

// إضافة طريقة دفع جديدة
export async function POST(request: NextRequest) {
  try {
    const { paymentMethodId } = await request.json()

    if (!paymentMethodId) {
      return NextResponse.json(
        { error: 'معرف طريقة الدفع مطلوب' },
        { status: 400 }
      )
    }

    const userEmail = 'user@example.com' // استبدل بالطريقة الفعلية
    const userId = 'user_123' // استبدل بالطريقة الفعلية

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

    // ربط طريقة الدفع بالعميل
    await stripe.paymentMethods.attach(paymentMethodId, {
      customer: customer.id,
    })

    // جعل طريقة الدفع افتراضية إذا لم تكن هناك طريقة افتراضية
    if (!customer.invoice_settings.default_payment_method) {
      await stripe.customers.update(customer.id, {
        invoice_settings: {
          default_payment_method: paymentMethodId,
        },
      })
    }

    return NextResponse.json({ success: true })
  } catch (error) {
    console.error('Error adding payment method:', error)
    return NextResponse.json(
      { error: 'فشل في إضافة طريقة الدفع' },
      { status: 500 }
    )
  }
}

// حذف طريقة دفع
export async function DELETE(request: NextRequest) {
  try {
    const { paymentMethodId } = await request.json()

    if (!paymentMethodId) {
      return NextResponse.json(
        { error: 'معرف طريقة الدفع مطلوب' },
        { status: 400 }
      )
    }

    // فصل طريقة الدفع عن العميل
    await stripe.paymentMethods.detach(paymentMethodId)

    return NextResponse.json({ success: true })
  } catch (error) {
    console.error('Error deleting payment method:', error)
    return NextResponse.json(
      { error: 'فشل في حذف طريقة الدفع' },
      { status: 500 }
    )
  }
}