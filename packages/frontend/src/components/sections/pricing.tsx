'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { Check, X, Star, Zap, Crown, Rocket } from 'lucide-react';
import { cn } from '@/lib/utils';

const plans = [
  {
    name: 'Starter',
    description: 'Perfect for small businesses getting started',
    icon: Zap,
    price: {
      monthly: 29,
      yearly: 290
    },
    features: [
      { name: '1,000 messages/month', included: true },
      { name: '1 WhatsApp number', included: true },
      { name: 'Basic AI responses', included: true },
      { name: 'Email support', included: true },
      { name: 'Basic analytics', included: true },
      { name: 'Custom workflows', included: false },
      { name: 'Advanced AI models', included: false },
      { name: 'Priority support', included: false },
      { name: 'White-label solution', included: false }
    ],
    cta: 'Start Free Trial',
    popular: false
  },
  {
    name: 'Professional',
    description: 'Ideal for growing businesses',
    icon: Star,
    price: {
      monthly: 99,
      yearly: 990
    },
    features: [
      { name: '10,000 messages/month', included: true },
      { name: '3 WhatsApp numbers', included: true },
      { name: 'Advanced AI responses', included: true },
      { name: 'Priority email support', included: true },
      { name: 'Advanced analytics', included: true },
      { name: 'Custom workflows', included: true },
      { name: 'Advanced AI models', included: true },
      { name: 'Phone support', included: true },
      { name: 'White-label solution', included: false }
    ],
    cta: 'Start Free Trial',
    popular: true
  },
  {
    name: 'Enterprise',
    description: 'For large organizations with custom needs',
    icon: Crown,
    price: {
      monthly: 299,
      yearly: 2990
    },
    features: [
      { name: 'Unlimited messages', included: true },
      { name: 'Unlimited WhatsApp numbers', included: true },
      { name: 'Custom AI training', included: true },
      { name: '24/7 dedicated support', included: true },
      { name: 'Enterprise analytics', included: true },
      { name: 'Custom workflows', included: true },
      { name: 'Advanced AI models', included: true },
      { name: 'Priority support', included: true },
      { name: 'White-label solution', included: true }
    ],
    cta: 'Contact Sales',
    popular: false
  }
];

const faqs = [
  {
    question: 'Can I change my plan anytime?',
    answer: 'Yes, you can upgrade or downgrade your plan at any time. Changes will be reflected in your next billing cycle.'
  },
  {
    question: 'What happens if I exceed my message limit?',
    answer: 'We\'ll notify you when you\'re approaching your limit. You can either upgrade your plan or purchase additional message credits.'
  },
  {
    question: 'Do you offer refunds?',
    answer: 'We offer a 30-day money-back guarantee for all paid plans. No questions asked.'
  },
  {
    question: 'Is there a setup fee?',
    answer: 'No, there are no setup fees or hidden costs. You only pay for your chosen plan.'
  },
  {
    question: 'Can I use my own WhatsApp Business account?',
    answer: 'Yes, you can connect your existing WhatsApp Business account or we can help you set up a new one.'
  },
  {
    question: 'What kind of support do you provide?',
    answer: 'We provide email support for all plans, phone support for Professional and Enterprise, and 24/7 dedicated support for Enterprise customers.'
  }
];

export function Pricing() {
  const [isYearly, setIsYearly] = useState(false);
  const [openFaq, setOpenFaq] = useState<number | null>(null);

  return (
    <section id="pricing" className="py-24 sm:py-32">
      <div className="mx-auto max-w-7xl px-6 lg:px-8">
        {/* Section header */}
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-base font-semibold leading-7 text-whatsapp-green">
            Pricing
          </h2>
          <p className="mt-2 text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Choose the perfect plan for your business
          </p>
          <p className="mt-6 text-lg leading-8 text-muted-foreground">
            Start with our free trial and scale as you grow. All plans include our core AI features.
          </p>
        </div>

        {/* Billing toggle */}
        <div className="mt-16 flex justify-center">
          <div className="relative flex rounded-lg border bg-muted p-1">
            <button
              onClick={() => setIsYearly(false)}
              className={cn(
                "relative rounded-md px-4 py-2 text-sm font-medium transition-all",
                !isYearly
                  ? "bg-background text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              Monthly
            </button>
            <button
              onClick={() => setIsYearly(true)}
              className={cn(
                "relative rounded-md px-4 py-2 text-sm font-medium transition-all",
                isYearly
                  ? "bg-background text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              Yearly
              <span className="ml-2 rounded-full bg-whatsapp-green px-2 py-0.5 text-xs text-white">
                Save 20%
              </span>
            </button>
          </div>
        </div>

        {/* Pricing cards */}
        <div className="mt-16 grid grid-cols-1 gap-8 lg:grid-cols-3">
          {plans.map((plan, index) => (
            <div
              key={plan.name}
              className={cn(
                "relative rounded-2xl border bg-card p-8 transition-all duration-300",
                plan.popular
                  ? "border-whatsapp-green shadow-lg shadow-whatsapp-green/20 scale-105"
                  : "border-border hover:border-whatsapp-green/50 hover:shadow-lg"
              )}
            >
              {plan.popular && (
                <div className="absolute -top-4 left-1/2 -translate-x-1/2">
                  <div className="flex items-center rounded-full bg-whatsapp-green px-4 py-2 text-sm font-medium text-white">
                    <Star className="mr-1 h-4 w-4" />
                    Most Popular
                  </div>
                </div>
              )}
              
              <div className="flex items-center space-x-3">
                <div className={cn(
                  "flex h-12 w-12 items-center justify-center rounded-lg",
                  plan.popular ? "bg-whatsapp-green text-white" : "bg-whatsapp-green/10 text-whatsapp-green"
                )}>
                  <plan.icon className="h-6 w-6" />
                </div>
                <div>
                  <h3 className="text-xl font-semibold text-foreground">{plan.name}</h3>
                  <p className="text-sm text-muted-foreground">{plan.description}</p>
                </div>
              </div>
              
              <div className="mt-6">
                <div className="flex items-baseline space-x-2">
                  <span className="text-4xl font-bold text-foreground">
                    ${isYearly ? plan.price.yearly : plan.price.monthly}
                  </span>
                  <span className="text-muted-foreground">
                    /{isYearly ? 'year' : 'month'}
                  </span>
                </div>
                {isYearly && (
                  <p className="mt-1 text-sm text-muted-foreground">
                    ${Math.round(plan.price.yearly / 12)}/month billed annually
                  </p>
                )}
              </div>
              
              <ul className="mt-8 space-y-3">
                {plan.features.map((feature, featureIndex) => (
                  <li key={featureIndex} className="flex items-center space-x-3">
                    {feature.included ? (
                      <Check className="h-5 w-5 text-whatsapp-green" />
                    ) : (
                      <X className="h-5 w-5 text-muted-foreground" />
                    )}
                    <span className={cn(
                      "text-sm",
                      feature.included ? "text-foreground" : "text-muted-foreground"
                    )}>
                      {feature.name}
                    </span>
                  </li>
                ))}
              </ul>
              
              <div className="mt-8">
                {plan.name === 'Enterprise' ? (
                  <Button
                    variant={plan.popular ? "default" : "outline"}
                    className="w-full"
                    size="lg"
                  >
                    {plan.cta}
                  </Button>
                ) : (
                  <Link href="/register">
                    <Button
                      variant={plan.popular ? "default" : "outline"}
                      className="w-full"
                      size="lg"
                    >
                      {plan.cta}
                    </Button>
                  </Link>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Enterprise CTA */}
        <div className="mt-16 rounded-2xl border bg-gradient-to-r from-whatsapp-green/5 to-whatsapp-green/10 p-8 text-center">
          <Rocket className="mx-auto h-12 w-12 text-whatsapp-green" />
          <h3 className="mt-4 text-2xl font-bold text-foreground">
            Need a custom solution?
          </h3>
          <p className="mt-4 text-muted-foreground">
            We offer custom enterprise solutions with dedicated support, 
            custom integrations, and tailored AI training for your specific needs.
          </p>
          <div className="mt-6">
            <Button size="lg">
              Contact Enterprise Sales
            </Button>
          </div>
        </div>

        {/* FAQ Section */}
        <div className="mt-24">
          <div className="mx-auto max-w-2xl text-center">
            <h3 className="text-2xl font-bold text-foreground">
              Frequently Asked Questions
            </h3>
            <p className="mt-4 text-muted-foreground">
              Have questions? We have answers.
            </p>
          </div>
          
          <div className="mt-12 mx-auto max-w-3xl">
            <div className="space-y-4">
              {faqs.map((faq, index) => (
                <div key={index} className="border rounded-lg">
                  <button
                    onClick={() => setOpenFaq(openFaq === index ? null : index)}
                    className="w-full px-6 py-4 text-left flex items-center justify-between hover:bg-muted/50 transition-colors"
                  >
                    <span className="font-medium text-foreground">{faq.question}</span>
                    <div className={cn(
                      "transition-transform duration-200",
                      openFaq === index ? "rotate-180" : ""
                    )}>
                      <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                    </div>
                  </button>
                  {openFaq === index && (
                    <div className="px-6 pb-4">
                      <p className="text-muted-foreground">{faq.answer}</p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}