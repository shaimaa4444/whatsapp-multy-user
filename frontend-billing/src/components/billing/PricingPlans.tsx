"use client"

import { useState } from 'react'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Switch } from '@/components/ui/switch'
import { Label } from '@/components/ui/label'
import { Check, Zap, Crown, Building } from 'lucide-react'

interface Plan {
  id: string
  name: string
  description: string
  monthlyPrice: number
  yearlyPrice: number
  features: string[]
  popular?: boolean
  icon: React.ReactNode
  stripePriceId: {
    monthly: string
    yearly: string
  }
}

interface PricingPlansProps {
  currentPlan?: string
  onPlanSelect: (planId: string, priceId: string) => void
}

const plans: Plan[] = [
  {
    id: 'starter',
    name: 'المبتدئ',
    description: 'مثالي للأفراد والشركات الصغيرة',
    monthlyPrice: 29,
    yearlyPrice: 290,
    features: [
      '1,000 رسالة شهرياً',
      'دعم WhatsApp فقط',
      'ذكاء اصطناعي أساسي',
      'دعم فني عبر البريد الإلكتروني',
      'تحليلات أساسية'
    ],
    icon: <Zap className="h-6 w-6" />,
    stripePriceId: {
      monthly: 'price_starter_monthly',
      yearly: 'price_starter_yearly'
    }
  },
  {
    id: 'professional',
    name: 'المحترف',
    description: 'للشركات المتوسطة والفرق',
    monthlyPrice: 79,
    yearlyPrice: 790,
    features: [
      '10,000 رسالة شهرياً',
      'دعم متعدد المنصات',
      'ذكاء اصطناعي متقدم',
      'معالجة الملفات والصور',
      'دعم فني أولوية',
      'تحليلات متقدمة',
      'تكامل API'
    ],
    popular: true,
    icon: <Crown className="h-6 w-6" />,
    stripePriceId: {
      monthly: 'price_professional_monthly',
      yearly: 'price_professional_yearly'
    }
  },
  {
    id: 'enterprise',
    name: 'المؤسسات',
    description: 'للشركات الكبيرة والمؤسسات',
    monthlyPrice: 199,
    yearlyPrice: 1990,
    features: [
      'رسائل غير محدودة',
      'دعم جميع المنصات',
      'ذكاء اصطناعي مخصص',
      'معالجة متقدمة للملفات',
      'دعم فني 24/7',
      'تحليلات مؤسسية',
      'تكامل مخصص',
      'إدارة الفرق',
      'أمان متقدم'
    ],
    icon: <Building className="h-6 w-6" />,
    stripePriceId: {
      monthly: 'price_enterprise_monthly',
      yearly: 'price_enterprise_yearly'
    }
  }
]

export function PricingPlans({ currentPlan, onPlanSelect }: PricingPlansProps) {
  const [isYearly, setIsYearly] = useState(false)

  const handlePlanSelect = (plan: Plan) => {
    const priceId = isYearly ? plan.stripePriceId.yearly : plan.stripePriceId.monthly
    onPlanSelect(plan.id, priceId)
  }

  const getButtonText = (planId: string) => {
    if (currentPlan === planId) {
      return 'الخطة الحالية'
    }
    return 'اختيار الخطة'
  }

  return (
    <div className="w-full max-w-6xl mx-auto p-6">
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold mb-4">اختر الخطة المناسبة لك</h2>
        <p className="text-gray-600 mb-6">خطط مرنة تناسب جميع احتياجاتك</p>
        
        <div className="flex items-center justify-center gap-4 mb-8">
          <Label htmlFor="billing-toggle" className={!isYearly ? 'font-semibold' : ''}>
            شهري
          </Label>
          <Switch
            id="billing-toggle"
            checked={isYearly}
            onCheckedChange={setIsYearly}
          />
          <Label htmlFor="billing-toggle" className={isYearly ? 'font-semibold' : ''}>
            سنوي
          </Label>
          <Badge variant="secondary" className="mr-2">
            وفر 17%
          </Badge>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {plans.map((plan) => {
          const price = isYearly ? plan.yearlyPrice : plan.monthlyPrice
          const isCurrentPlan = currentPlan === plan.id
          
          return (
            <Card 
              key={plan.id} 
              className={`relative ${plan.popular ? 'border-blue-500 shadow-lg scale-105' : ''} ${isCurrentPlan ? 'border-green-500' : ''}`}
            >
              {plan.popular && (
                <Badge className="absolute -top-3 left-1/2 transform -translate-x-1/2 bg-blue-500">
                  الأكثر شعبية
                </Badge>
              )}
              
              <CardHeader className="text-center">
                <div className="flex justify-center mb-4">
                  {plan.icon}
                </div>
                <CardTitle className="text-xl">{plan.name}</CardTitle>
                <CardDescription>{plan.description}</CardDescription>
                <div className="mt-4">
                  <span className="text-3xl font-bold">${price}</span>
                  <span className="text-gray-600">/{isYearly ? 'سنة' : 'شهر'}</span>
                </div>
              </CardHeader>
              
              <CardContent>
                <ul className="space-y-3">
                  {plan.features.map((feature, index) => (
                    <li key={index} className="flex items-center gap-2">
                      <Check className="h-4 w-4 text-green-500 flex-shrink-0" />
                      <span className="text-sm">{feature}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>
              
              <CardFooter>
                <Button 
                  className="w-full" 
                  variant={plan.popular ? 'default' : 'outline'}
                  disabled={isCurrentPlan}
                  onClick={() => handlePlanSelect(plan)}
                >
                  {getButtonText(plan.id)}
                </Button>
              </CardFooter>
            </Card>
          )
        })}
      </div>
      
      <div className="text-center mt-8 text-sm text-gray-600">
        <p>جميع الخطط تشمل فترة تجريبية مجانية لمدة 14 يوم</p>
        <p>يمكنك إلغاء الاشتراك في أي وقت</p>
      </div>
    </div>
  )
}