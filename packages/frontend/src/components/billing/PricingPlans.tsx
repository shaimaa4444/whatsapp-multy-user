'use client';

import React, { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  CheckCircle,
  Crown,
  Zap,
  Shield,
  Star,
  Loader2,
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface Plan {
  id: string;
  name: string;
  description: string;
  monthlyPrice: number;
  yearlyPrice: number;
  features: string[];
  popular: boolean;
  current: boolean;
  stripePriceId: {
    monthly: string;
    yearly: string;
  };
  icon: React.ReactNode;
  color: string;
}

interface PricingPlansProps {
  currentPlan?: string;
  billingCycle: 'monthly' | 'yearly';
  onPlanSelect: (plan: Plan, billingCycle: 'monthly' | 'yearly') => void;
  isLoading?: boolean;
}

const plans: Plan[] = [
  {
    id: 'starter',
    name: 'Starter',
    description: 'Perfect for small businesses getting started',
    monthlyPrice: 19,
    yearlyPrice: 190,
    features: [
      '1,000 messages/month',
      'Basic AI responses',
      'Standard support',
      'Basic analytics',
      '1 WhatsApp number',
      'Email support',
    ],
    popular: false,
    current: false,
    stripePriceId: {
      monthly: 'price_starter_monthly',
      yearly: 'price_starter_yearly',
    },
    icon: <Zap className="h-6 w-6" />,
    color: 'blue',
  },
  {
    id: 'professional',
    name: 'Professional',
    description: 'Most popular for growing businesses',
    monthlyPrice: 49,
    yearlyPrice: 490,
    features: [
      '10,000 messages/month',
      'Advanced AI features',
      'Priority support',
      'Advanced analytics',
      '5 WhatsApp numbers',
      'Custom integrations',
      'API access',
      'Team collaboration',
    ],
    popular: true,
    current: true,
    stripePriceId: {
      monthly: 'price_professional_monthly',
      yearly: 'price_professional_yearly',
    },
    icon: <Crown className="h-6 w-6" />,
    color: 'green',
  },
  {
    id: 'enterprise',
    name: 'Enterprise',
    description: 'For large organizations with advanced needs',
    monthlyPrice: 99,
    yearlyPrice: 990,
    features: [
      'Unlimited messages',
      'Custom AI training',
      '24/7 dedicated support',
      'Advanced analytics',
      'Unlimited numbers',
      'White-label solution',
      'Full API access',
      'Custom integrations',
      'SLA guarantee',
      'Dedicated account manager',
    ],
    popular: false,
    current: false,
    stripePriceId: {
      monthly: 'price_enterprise_monthly',
      yearly: 'price_enterprise_yearly',
    },
    icon: <Shield className="h-6 w-6" />,
    color: 'purple',
  },
];

export default function PricingPlans({
  currentPlan,
  billingCycle,
  onPlanSelect,
  isLoading = false,
}: PricingPlansProps) {
  const [selectedPlan, setSelectedPlan] = useState<string | null>(null);

  const handlePlanSelect = (plan: Plan) => {
    setSelectedPlan(plan.id);
    onPlanSelect(plan, billingCycle);
  };

  const getButtonText = (plan: Plan) => {
    if (plan.current) return 'Current Plan';
    if (plan.id === currentPlan) return 'Current Plan';
    
    const currentPlanIndex = plans.findIndex(p => p.id === currentPlan);
    const planIndex = plans.findIndex(p => p.id === plan.id);
    
    if (planIndex > currentPlanIndex) return 'Upgrade';
    if (planIndex < currentPlanIndex) return 'Downgrade';
    return 'Select Plan';
  };

  const getYearlySavings = (plan: Plan) => {
    const monthlyCost = plan.monthlyPrice * 12;
    const savings = monthlyCost - plan.yearlyPrice;
    const percentage = Math.round((savings / monthlyCost) * 100);
    return { amount: savings, percentage };
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
      {plans.map((plan) => {
        const isCurrentPlan = plan.current || plan.id === currentPlan;
        const savings = getYearlySavings(plan);
        const price = billingCycle === 'monthly' ? plan.monthlyPrice : plan.yearlyPrice;
        const isProcessing = selectedPlan === plan.id && isLoading;

        return (
          <Card
            key={plan.id}
            className={cn(
              'relative transition-all duration-200 hover:shadow-lg',
              plan.popular && 'ring-2 ring-whatsapp-green shadow-lg scale-105',
              isCurrentPlan && 'border-whatsapp-green bg-green-50/50'
            )}
          >
            {plan.popular && (
              <div className="absolute -top-3 left-1/2 transform -translate-x-1/2">
                <Badge className="bg-whatsapp-green text-white px-3 py-1">
                  <Star className="mr-1 h-3 w-3" />
                  Most Popular
                </Badge>
              </div>
            )}

            <CardHeader className="text-center pb-4">
              <div className={cn(
                'mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full',
                plan.color === 'blue' && 'bg-blue-100 text-blue-600',
                plan.color === 'green' && 'bg-green-100 text-green-600',
                plan.color === 'purple' && 'bg-purple-100 text-purple-600'
              )}>
                {plan.icon}
              </div>
              
              <CardTitle className="text-xl">{plan.name}</CardTitle>
              <p className="text-sm text-gray-600 mt-2">{plan.description}</p>
              
              <div className="mt-4">
                <div className="flex items-baseline justify-center">
                  <span className="text-4xl font-bold text-gray-900">${price}</span>
                  <span className="text-gray-600 ml-1">
                    /{billingCycle === 'monthly' ? 'month' : 'year'}
                  </span>
                </div>
                
                {billingCycle === 'yearly' && savings.percentage > 0 && (
                  <div className="mt-2">
                    <Badge variant="secondary" className="text-green-700 bg-green-100">
                      Save ${savings.amount} ({savings.percentage}% off)
                    </Badge>
                  </div>
                )}
                
                {isCurrentPlan && (
                  <Badge className="mt-2 bg-whatsapp-green text-white">
                    Current Plan
                  </Badge>
                )}
              </div>
            </CardHeader>

            <CardContent className="pt-0">
              <ul className="space-y-3 mb-6">
                {plan.features.map((feature, index) => (
                  <li key={index} className="flex items-start space-x-3">
                    <CheckCircle className="h-4 w-4 text-green-600 mt-0.5 flex-shrink-0" />
                    <span className="text-sm text-gray-700">{feature}</span>
                  </li>
                ))}
              </ul>

              <Button
                onClick={() => handlePlanSelect(plan)}
                disabled={isCurrentPlan || isProcessing}
                className={cn(
                  'w-full',
                  plan.popular
                    ? 'bg-whatsapp-green hover:bg-whatsapp-green/90 text-white'
                    : 'bg-gray-900 hover:bg-gray-800 text-white',
                  isCurrentPlan && 'bg-gray-100 text-gray-500 cursor-not-allowed'
                )}
                variant={plan.popular ? 'default' : 'secondary'}
              >
                {isProcessing ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Processing...
                  </>
                ) : (
                  getButtonText(plan)
                )}
              </Button>

              {plan.id === 'enterprise' && (
                <p className="text-xs text-center text-gray-500 mt-3">
                  Contact sales for custom pricing
                </p>
              )}
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}