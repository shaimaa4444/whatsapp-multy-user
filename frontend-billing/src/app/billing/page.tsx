"use client"

import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { PricingPlans } from '@/components/billing/PricingPlans'
import { StripeProvider } from '@/components/billing/StripeProvider'
import { PaymentForm } from '@/components/billing/PaymentForm'
import { AddPaymentMethod } from '@/components/billing/AddPaymentMethod'
import { CreditCard, Calendar, DollarSign, Settings, Plus, Trash2 } from 'lucide-react'

interface PaymentMethod {
  id: string
  brand: string
  last4: string
  exp_month: number
  exp_year: number
  isDefault: boolean
}

interface Subscription {
  id: string
  status: string
  plan: string
  amount: number
  currency: string
  current_period_end: number
  cancel_at_period_end: boolean
}

export default function BillingPage() {
  const [subscription, setSubscription] = useState<Subscription | null>(null)
  const [paymentMethods, setPaymentMethods] = useState<PaymentMethod[]>([])
  const [showPricingPlans, setShowPricingPlans] = useState(false)
  const [showPaymentForm, setShowPaymentForm] = useState(false)
  const [showAddPayment, setShowAddPayment] = useState(false)
  const [selectedPlan, setSelectedPlan] = useState<string | null>(null)
  const [clientSecret, setClientSecret] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  // تحميل بيانات الاشتراك وطرق الدفع
  useEffect(() => {
    loadSubscriptionData()
    loadPaymentMethods()
  }, [])

  const loadSubscriptionData = async () => {
    try {
      const response = await fetch('/api/billing/subscription')
      if (response.ok) {
        const data = await response.json()
        setSubscription(data.subscription)
      }
    } catch (error) {
      console.error('Error loading subscription:', error)
    }
  }

  const loadPaymentMethods = async () => {
    try {
      const response = await fetch('/api/billing/payment-methods')
      if (response.ok) {
        const data = await response.json()
        setPaymentMethods(data.paymentMethods || [])
      }
    } catch (error) {
      console.error('Error loading payment methods:', error)
    }
  }

  const handlePlanSelect = async (planId: string, priceId: string) => {
    setIsLoading(true)
    setSelectedPlan(planId)

    try {
      const response = await fetch('/api/billing/create-subscription', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ priceId }),
      })

      if (!response.ok) {
        throw new Error('فشل في إنشاء الاشتراك')
      }

      const data = await response.json()
      setClientSecret(data.clientSecret)
      setShowPaymentForm(true)
    } catch (error) {
      console.error('Error creating subscription:', error)
      alert('حدث خطأ أثناء إنشاء الاشتراك')
    } finally {
      setIsLoading(false)
    }
  }

  const handlePaymentSuccess = () => {
    setShowPaymentForm(false)
    setClientSecret(null)
    setSelectedPlan(null)
    loadSubscriptionData()
    alert('تم تفعيل الاشتراك بنجاح!')
  }

  const handlePaymentCancel = () => {
    setShowPaymentForm(false)
    setClientSecret(null)
    setSelectedPlan(null)
  }

  const handleAddPaymentSuccess = () => {
    setShowAddPayment(false)
    loadPaymentMethods()
    alert('تم إضافة طريقة الدفع بنجاح!')
  }

  const handleDeletePaymentMethod = async (paymentMethodId: string) => {
    if (!confirm('هل أنت متأكد من حذف طريقة الدفع هذه؟')) {
      return
    }

    try {
      const response = await fetch('/api/billing/payment-methods', {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ paymentMethodId }),
      })

      if (response.ok) {
        loadPaymentMethods()
        alert('تم حذف طريقة الدفع بنجاح')
      } else {
        throw new Error('فشل في حذف طريقة الدفع')
      }
    } catch (error) {
      console.error('Error deleting payment method:', error)
      alert('حدث خطأ أثناء حذف طريقة الدفع')
    }
  }

  const formatDate = (timestamp: number) => {
    return new Date(timestamp * 1000).toLocaleDateString('ar-SA')
  }

  const getStatusBadge = (status: string) => {
    const statusMap: Record<string, { variant: 'default' | 'secondary' | 'destructive' | 'outline', text: string }> = {
      active: { variant: 'default', text: 'نشط' },
      trialing: { variant: 'secondary', text: 'فترة تجريبية' },
      past_due: { variant: 'destructive', text: 'متأخر' },
      canceled: { variant: 'outline', text: 'ملغي' },
      unpaid: { variant: 'destructive', text: 'غير مدفوع' }
    }

    const statusInfo = statusMap[status] || { variant: 'outline' as const, text: status }
    return <Badge variant={statusInfo.variant}>{statusInfo.text}</Badge>
  }

  return (
    <StripeProvider clientSecret={clientSecret || undefined}>
      <div className="container mx-auto p-6 max-w-6xl">
        <div className="mb-8">
          <h1 className="text-3xl font-bold mb-2">إدارة الفوترة</h1>
          <p className="text-gray-600">إدارة اشتراكك وطرق الدفع</p>
        </div>

        {/* معلومات الاشتراك الحالي */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <DollarSign className="h-5 w-5" />
                الاشتراك الحالي
              </CardTitle>
            </CardHeader>
            <CardContent>
              {subscription ? (
                <div className="space-y-4">
                  <div className="flex justify-between items-center">
                    <span>الخطة:</span>
                    <span className="font-semibold">{subscription.plan}</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span>الحالة:</span>
                    {getStatusBadge(subscription.status)}
                  </div>
                  <div className="flex justify-between items-center">
                    <span>المبلغ:</span>
                    <span className="font-semibold">
                      ${subscription.amount} {subscription.currency.toUpperCase()}
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span>تاريخ التجديد:</span>
                    <span>{formatDate(subscription.current_period_end)}</span>
                  </div>
                  {subscription.cancel_at_period_end && (
                    <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-md">
                      <p className="text-sm text-yellow-800">
                        سيتم إلغاء الاشتراك في نهاية الفترة الحالية
                      </p>
                    </div>
                  )}
                </div>
              ) : (
                <div className="text-center py-6">
                  <p className="text-gray-600 mb-4">لا يوجد اشتراك نشط</p>
                  <Button onClick={() => setShowPricingPlans(true)}>
                    اختيار خطة
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <CreditCard className="h-5 w-5" />
                طرق الدفع
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {paymentMethods.length > 0 ? (
                  paymentMethods.map((method) => (
                    <div key={method.id} className="flex items-center justify-between p-3 border rounded-md">
                      <div className="flex items-center gap-3">
                        <CreditCard className="h-4 w-4" />
                        <div>
                          <p className="font-medium">
                            **** **** **** {method.last4}
                          </p>
                          <p className="text-sm text-gray-600">
                            {method.brand.toUpperCase()} • {method.exp_month}/{method.exp_year}
                          </p>
                        </div>
                        {method.isDefault && (
                          <Badge variant="secondary">افتراضي</Badge>
                        )}
                      </div>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleDeletePaymentMethod(method.id)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  ))
                ) : (
                  <p className="text-gray-600 text-center py-4">
                    لا توجد طرق دفع محفوظة
                  </p>
                )}
                <Button
                  variant="outline"
                  className="w-full"
                  onClick={() => setShowAddPayment(true)}
                >
                  <Plus className="h-4 w-4 mr-2" />
                  إضافة طريقة دفع
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* أزرار الإجراءات */}
        <div className="flex gap-4 mb-8">
          <Button onClick={() => setShowPricingPlans(true)}>
            {subscription ? 'تغيير الخطة' : 'اختيار خطة'}
          </Button>
          {subscription && (
            <Button variant="outline">
              <Settings className="h-4 w-4 mr-2" />
              إعدادات الاشتراك
            </Button>
          )}
        </div>

        {/* نافذة اختيار الخطط */}
        {showPricingPlans && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-lg max-w-6xl w-full max-h-[90vh] overflow-y-auto">
              <div className="p-6">
                <div className="flex justify-between items-center mb-6">
                  <h2 className="text-2xl font-bold">اختيار الخطة</h2>
                  <Button variant="outline" onClick={() => setShowPricingPlans(false)}>
                    إغلاق
                  </Button>
                </div>
                <PricingPlans
                  currentPlan={subscription?.plan}
                  onPlanSelect={handlePlanSelect}
                />
              </div>
            </div>
          </div>
        )}

        {/* نافذة الدفع */}
        {showPaymentForm && clientSecret && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-lg p-6">
              <PaymentForm
                onSuccess={handlePaymentSuccess}
                onCancel={handlePaymentCancel}
                planName={selectedPlan || undefined}
              />
            </div>
          </div>
        )}

        {/* نافذة إضافة طريقة دفع */}
        {showAddPayment && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-lg p-6">
              <AddPaymentMethod
                onSuccess={handleAddPaymentSuccess}
                onCancel={() => setShowAddPayment(false)}
              />
            </div>
          </div>
        )}
      </div>
    </StripeProvider>
  )
}