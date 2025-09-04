'use client';

import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  CreditCard,
  Download,
  Calendar,
  DollarSign,
  TrendingUp,
  AlertCircle,
  CheckCircle,
  Clock,
  Receipt,
  Settings,
  Plus,
  Edit,
  Trash2,
  Star,
  Crown,
  Zap,
  Shield
} from 'lucide-react';
import { cn } from '@/lib/utils';
import StripeProvider from '@/components/billing/StripeProvider';
import PaymentForm from '@/components/billing/PaymentForm';
import AddPaymentMethod from '@/components/billing/AddPaymentMethod';
import PricingPlans from '@/components/billing/PricingPlans';

const currentPlan = {
  name: 'Professional',
  price: 49,
  billing: 'monthly',
  nextBilling: '2024-02-15',
  status: 'active',
  features: [
    '10,000 messages/month',
    'Advanced AI features',
    'Analytics dashboard',
    'Priority support',
    'Custom integrations'
  ]
};

const plans = [
  {
    id: 'starter',
    name: 'Starter',
    description: 'Perfect for small businesses',
    monthlyPrice: 19,
    yearlyPrice: 190,
    features: [
      '1,000 messages/month',
      'Basic AI responses',
      'Standard support',
      'Basic analytics',
      '1 WhatsApp number'
    ],
    popular: false,
    current: false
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
      'Custom integrations'
    ],
    popular: true,
    current: true
  },
  {
    id: 'enterprise',
    name: 'Enterprise',
    description: 'For large organizations',
    monthlyPrice: 99,
    yearlyPrice: 990,
    features: [
      'Unlimited messages',
      'Custom AI training',
      '24/7 dedicated support',
      'Advanced analytics',
      'Unlimited numbers',
      'White-label solution',
      'API access'
    ],
    popular: false,
    current: false
  }
];

const invoices = [
  {
    id: 'INV-2024-001',
    date: '2024-01-15',
    amount: 49.00,
    status: 'paid',
    plan: 'Professional',
    period: 'Jan 15 - Feb 14, 2024'
  },
  {
    id: 'INV-2023-012',
    date: '2023-12-15',
    amount: 49.00,
    status: 'paid',
    plan: 'Professional',
    period: 'Dec 15 - Jan 14, 2024'
  },
  {
    id: 'INV-2023-011',
    date: '2023-11-15',
    amount: 49.00,
    status: 'paid',
    plan: 'Professional',
    period: 'Nov 15 - Dec 14, 2023'
  },
  {
    id: 'INV-2023-010',
    date: '2023-10-15',
    amount: 19.00,
    status: 'paid',
    plan: 'Starter',
    period: 'Oct 15 - Nov 14, 2023'
  }
];

const paymentMethods = [
  {
    id: 1,
    type: 'card',
    brand: 'visa',
    last4: '4242',
    expiryMonth: 12,
    expiryYear: 2025,
    isDefault: true
  },
  {
    id: 2,
    type: 'card',
    brand: 'mastercard',
    last4: '8888',
    expiryMonth: 8,
    expiryYear: 2026,
    isDefault: false
  }
];

const usageStats = {
  messagesUsed: 7234,
  messagesLimit: 10000,
  aiRequestsUsed: 1456,
  aiRequestsLimit: 2000,
  storageUsed: 2.4,
  storageLimit: 10
};

const getStatusColor = (status: string) => {
  switch (status) {
    case 'active':
      return 'text-green-600';
    case 'past_due':
      return 'text-orange-600';
    case 'canceled':
      return 'text-red-600';
    default:
      return 'text-gray-600';
  }
};

const getStatusIcon = (status: string) => {
  switch (status) {
    case 'paid':
      return <CheckCircle className="h-4 w-4 text-green-600" />;
    case 'pending':
      return <Clock className="h-4 w-4 text-orange-600" />;
    case 'failed':
      return <AlertCircle className="h-4 w-4 text-red-600" />;
    default:
      return <Clock className="h-4 w-4 text-gray-600" />;
  }
};

const getCardIcon = (brand: string) => {
  switch (brand) {
    case 'visa':
      return '💳';
    case 'mastercard':
      return '💳';
    case 'amex':
      return '💳';
    default:
      return '💳';
  }
};

export default function BillingPage() {
  const [billingCycle, setBillingCycle] = useState<'monthly' | 'yearly'>('monthly');
  const [showAddPayment, setShowAddPayment] = useState(false);
  const [showPaymentForm, setShowPaymentForm] = useState(false);
  const [selectedPlan, setSelectedPlan] = useState<any>(null);
  const [clientSecret, setClientSecret] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handlePlanSelect = async (plan: any, cycle: 'monthly' | 'yearly') => {
    setIsLoading(true);
    try {
      const response = await fetch('/api/billing/create-subscription', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          planId: plan.id,
          billingCycle: cycle,
        }),
      });

      const data = await response.json();
      
      if (data.clientSecret) {
        setSelectedPlan(plan);
        setClientSecret(data.clientSecret);
        setShowPaymentForm(true);
      } else {
        console.error('Failed to create subscription:', data.error);
      }
    } catch (error) {
      console.error('Error creating subscription:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handlePaymentSuccess = () => {
    setShowPaymentForm(false);
    setClientSecret(null);
    setSelectedPlan(null);
    // Refresh page or update UI
    window.location.reload();
  };

  const handlePaymentCancel = () => {
    setShowPaymentForm(false);
    setClientSecret(null);
    setSelectedPlan(null);
  };

  const handleAddPaymentSuccess = () => {
    setShowAddPayment(false);
    // Refresh payment methods
  };

  return (
    <StripeProvider>
      <div className="min-h-screen bg-gray-50/50">
        <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
          {/* Header */}
          <div className="mb-8">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h1 className="text-3xl font-bold text-gray-900">Billing & Subscription</h1>
                <p className="mt-2 text-gray-600">
                  Manage your subscription, billing, and payment methods.
                </p>
              </div>
              <div className="flex gap-3">
                <Button variant="outline" size="sm">
                  <Download className="mr-2 h-4 w-4" />
                  Download Invoices
                </Button>
                <Button variant="outline" size="sm">
                  <Settings className="mr-2 h-4 w-4" />
                  Billing Settings
                </Button>
              </div>
            </div>
          </div>

        {/* Current Plan Overview */}
        <Card className="mb-8">
          <CardContent className="p-6">
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
              <div className="lg:col-span-2">
                <div className="flex items-center space-x-3">
                  <div className="rounded-lg bg-whatsapp-green p-2">
                    <Crown className="h-6 w-6 text-white" />
                  </div>
                  <div>
                    <h3 className="text-xl font-semibold text-gray-900">{currentPlan.name} Plan</h3>
                    <p className="text-gray-600">
                      ${currentPlan.price}/{currentPlan.billing} • Next billing: {currentPlan.nextBilling}
                    </p>
                  </div>
                  <div className={cn(
                    'rounded-full px-3 py-1 text-sm font-medium',
                    currentPlan.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                  )}>
                    {currentPlan.status}
                  </div>
                </div>
                <div className="mt-4 grid grid-cols-2 gap-4">
                  {currentPlan.features.map((feature, index) => (
                    <div key={index} className="flex items-center space-x-2">
                      <CheckCircle className="h-4 w-4 text-green-600" />
                      <span className="text-sm text-gray-600">{feature}</span>
                    </div>
                  ))}
                </div>
              </div>
              <div className="space-y-3">
                <Button className="w-full bg-whatsapp-green hover:bg-whatsapp-green/90">
                  Upgrade Plan
                </Button>
                <Button variant="outline" className="w-full">
                  Change Plan
                </Button>
                <Button variant="outline" className="w-full text-red-600 hover:text-red-700">
                  Cancel Subscription
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Usage Statistics */}
        <Card className="mb-8">
          <CardHeader>
            <CardTitle>Usage This Month</CardTitle>
            <CardDescription>
              Track your current usage against plan limits
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-3">
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">Messages</span>
                  <span className="text-sm text-gray-600">
                    {usageStats.messagesUsed.toLocaleString()} / {usageStats.messagesLimit.toLocaleString()}
                  </span>
                </div>
                <div className="h-2 rounded-full bg-gray-200">
                  <div
                    className="h-2 rounded-full bg-blue-500"
                    style={{ width: `${(usageStats.messagesUsed / usageStats.messagesLimit) * 100}%` }}
                  />
                </div>
                <p className="mt-1 text-xs text-gray-500">
                  {Math.round((usageStats.messagesUsed / usageStats.messagesLimit) * 100)}% used
                </p>
              </div>
              
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">AI Requests</span>
                  <span className="text-sm text-gray-600">
                    {usageStats.aiRequestsUsed.toLocaleString()} / {usageStats.aiRequestsLimit.toLocaleString()}
                  </span>
                </div>
                <div className="h-2 rounded-full bg-gray-200">
                  <div
                    className="h-2 rounded-full bg-purple-500"
                    style={{ width: `${(usageStats.aiRequestsUsed / usageStats.aiRequestsLimit) * 100}%` }}
                  />
                </div>
                <p className="mt-1 text-xs text-gray-500">
                  {Math.round((usageStats.aiRequestsUsed / usageStats.aiRequestsLimit) * 100)}% used
                </p>
              </div>
              
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">Storage</span>
                  <span className="text-sm text-gray-600">
                    {usageStats.storageUsed} GB / {usageStats.storageLimit} GB
                  </span>
                </div>
                <div className="h-2 rounded-full bg-gray-200">
                  <div
                    className="h-2 rounded-full bg-green-500"
                    style={{ width: `${(usageStats.storageUsed / usageStats.storageLimit) * 100}%` }}
                  />
                </div>
                <p className="mt-1 text-xs text-gray-500">
                  {Math.round((usageStats.storageUsed / usageStats.storageLimit) * 100)}% used
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
          {/* Available Plans */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Available Plans</CardTitle>
                  <CardDescription>
                    Choose the plan that fits your needs
                  </CardDescription>
                </div>
                <div className="flex rounded-lg border border-gray-300 bg-white">
                  <Button
                    variant={billingCycle === 'monthly' ? 'default' : 'ghost'}
                    size="sm"
                    onClick={() => setBillingCycle('monthly')}
                    className={cn(
                      'rounded-none rounded-l-lg',
                      billingCycle === 'monthly' && 'bg-whatsapp-green hover:bg-whatsapp-green/90'
                    )}
                  >
                    Monthly
                  </Button>
                  <Button
                    variant={billingCycle === 'yearly' ? 'default' : 'ghost'}
                    size="sm"
                    onClick={() => setBillingCycle('yearly')}
                    className={cn(
                      'rounded-none rounded-r-lg',
                      billingCycle === 'yearly' && 'bg-whatsapp-green hover:bg-whatsapp-green/90'
                    )}
                  >
                    Yearly
                    <span className="ml-1 rounded-full bg-green-100 px-1.5 py-0.5 text-xs text-green-800">
                      Save 20%
                    </span>
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {plans.map((plan) => (
                  <div
                    key={plan.id}
                    className={cn(
                      'rounded-lg border p-4 transition-colors',
                      plan.current ? 'border-whatsapp-green bg-green-50' : 'border-gray-200 hover:border-gray-300',
                      plan.popular && 'ring-2 ring-whatsapp-green'
                    )}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center space-x-2">
                          <h4 className="font-semibold text-gray-900">{plan.name}</h4>
                          {plan.popular && (
                            <span className="rounded-full bg-whatsapp-green px-2 py-1 text-xs font-medium text-white">
                              Popular
                            </span>
                          )}
                          {plan.current && (
                            <span className="rounded-full bg-blue-100 px-2 py-1 text-xs font-medium text-blue-800">
                              Current
                            </span>
                          )}
                        </div>
                        <p className="mt-1 text-sm text-gray-600">{plan.description}</p>
                        <div className="mt-2">
                          <span className="text-2xl font-bold text-gray-900">
                            ${billingCycle === 'monthly' ? plan.monthlyPrice : plan.yearlyPrice}
                          </span>
                          <span className="text-gray-600">/{billingCycle === 'monthly' ? 'month' : 'year'}</span>
                        </div>
                        <ul className="mt-3 space-y-1">
                          {plan.features.slice(0, 3).map((feature, index) => (
                            <li key={index} className="flex items-center text-sm text-gray-600">
                              <CheckCircle className="mr-2 h-3 w-3 text-green-600" />
                              {feature}
                            </li>
                          ))}
                          {plan.features.length > 3 && (
                            <li className="text-sm text-gray-500">+{plan.features.length - 3} more features</li>
                          )}
                        </ul>
                      </div>
                      <div className="ml-4">
                        {plan.current ? (
                          <Button variant="outline" size="sm" disabled>
                            Current Plan
                          </Button>
                        ) : (
                          <Button size="sm" className="bg-whatsapp-green hover:bg-whatsapp-green/90">
                            {plan.monthlyPrice > currentPlan.price ? 'Upgrade' : 'Downgrade'}
                          </Button>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Payment Methods */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Payment Methods</CardTitle>
                  <CardDescription>
                    Manage your payment methods
                  </CardDescription>
                </div>
                <Button
                  size="sm"
                  onClick={() => setShowAddPayment(!showAddPayment)}
                  className="bg-whatsapp-green hover:bg-whatsapp-green/90"
                >
                  <Plus className="mr-2 h-4 w-4" />
                  Add Method
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {paymentMethods.map((method) => (
                  <div
                    key={method.id}
                    className={cn(
                      'rounded-lg border p-4',
                      method.isDefault ? 'border-whatsapp-green bg-green-50' : 'border-gray-200'
                    )}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-3">
                        <div className="text-2xl">{getCardIcon(method.brand)}</div>
                        <div>
                          <div className="flex items-center space-x-2">
                            <span className="font-medium text-gray-900 capitalize">
                              {method.brand} •••• {method.last4}
                            </span>
                            {method.isDefault && (
                              <span className="rounded-full bg-whatsapp-green px-2 py-1 text-xs font-medium text-white">
                                Default
                              </span>
                            )}
                          </div>
                          <p className="text-sm text-gray-600">
                            Expires {method.expiryMonth}/{method.expiryYear}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center space-x-2">
                        <Button variant="ghost" size="sm">
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="sm">
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Billing History */}
        <Card className="mt-8">
          <CardHeader>
            <CardTitle>Billing History</CardTitle>
            <CardDescription>
              View and download your past invoices
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="border-b border-gray-200">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Invoice
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Date
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Plan
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Period
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Amount
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Status
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {invoices.map((invoice) => (
                    <tr key={invoice.id} className="hover:bg-gray-50">
                      <td className="px-4 py-4 text-sm font-medium text-gray-900">
                        {invoice.id}
                      </td>
                      <td className="px-4 py-4 text-sm text-gray-900">{invoice.date}</td>
                      <td className="px-4 py-4 text-sm text-gray-900">{invoice.plan}</td>
                      <td className="px-4 py-4 text-sm text-gray-600">{invoice.period}</td>
                      <td className="px-4 py-4 text-sm text-gray-900">${invoice.amount.toFixed(2)}</td>
                      <td className="px-4 py-4">
                        <div className="flex items-center space-x-1">
                          {getStatusIcon(invoice.status)}
                          <span className={cn('text-sm capitalize', getStatusColor(invoice.status))}>
                            {invoice.status}
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-4">
                        <div className="flex items-center space-x-2">
                          <Button variant="ghost" size="sm">
                            <Download className="h-4 w-4" />
                          </Button>
                          <Button variant="ghost" size="sm">
                            <Receipt className="h-4 w-4" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        {/* Pricing Plans Modal */}
        {showPaymentForm && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-lg max-w-4xl w-full max-h-[90vh] overflow-y-auto">
              <div className="p-6">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-2xl font-bold">Choose Subscription Plan</h2>
                  <Button 
                    variant="ghost" 
                    size="sm"
                    onClick={handlePaymentCancel}
                  >
                    ✕
                  </Button>
                </div>
                
                {!clientSecret ? (
                  <PricingPlans 
                    onPlanSelect={handlePlanSelect}
                    currentPlan={currentPlan.name}
                    billingCycle={billingCycle}
                    setBillingCycle={setBillingCycle}
                    isLoading={isLoading}
                  />
                ) : (
                  <div className="space-y-6">
                    <div className="text-center">
                      <h3 className="text-xl font-semibold mb-2">
                        Complete Payment for {selectedPlan?.name} Plan
                      </h3>
                      <p className="text-muted-foreground">
                        Enter your credit card details to complete the subscription
                      </p>
                    </div>
                    
                    <PaymentForm 
                      clientSecret={clientSecret}
                      onSuccess={handlePaymentSuccess}
                      onCancel={handlePaymentCancel}
                    />
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Add Payment Method Modal */}
        {showAddPayment && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-lg max-w-md w-full">
              <div className="p-6">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-xl font-bold">Add New Payment Method</h2>
                  <Button 
                    variant="ghost" 
                    size="sm"
                    onClick={() => setShowAddPayment(false)}
                  >
                    ✕
                  </Button>
                </div>
                
                <AddPaymentMethod 
                  onSuccess={handleAddPaymentSuccess}
                  onCancel={() => setShowAddPayment(false)}
                />
              </div>
            </div>
          </div>
        )}
        </div>
      </div>
    </StripeProvider>
  );
}