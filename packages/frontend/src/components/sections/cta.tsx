'use client';

import React from 'react';
import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { ArrowRight, MessageCircle, Zap, Shield, Star } from 'lucide-react';

const benefits = [
  {
    icon: Zap,
    title: 'Quick Setup',
    description: 'Get started in under 5 minutes'
  },
  {
    icon: Shield,
    title: 'Risk-Free',
    description: '30-day money-back guarantee'
  },
  {
    icon: Star,
    title: 'Proven Results',
    description: 'Join 10,000+ satisfied customers'
  }
];

const features = [
  'AI-powered conversations',
  '24/7 automated support',
  'Advanced analytics',
  'Multi-language support',
  'Enterprise security',
  'Custom integrations'
];

export function CTA() {
  return (
    <section className="relative overflow-hidden bg-gradient-to-br from-whatsapp-green to-whatsapp-green/90 py-24 sm:py-32">
      {/* Background pattern */}
      <div className="absolute inset-0 bg-grid-pattern opacity-10" />
      
      {/* Floating elements */}
      <div className="absolute left-1/4 top-1/4 h-64 w-64 rounded-full bg-white/5 blur-3xl" />
      <div className="absolute right-1/4 bottom-1/4 h-96 w-96 rounded-full bg-white/5 blur-3xl" />
      
      <div className="relative mx-auto max-w-7xl px-6 lg:px-8">
        <div className="mx-auto max-w-4xl text-center">
          {/* Main heading */}
          <h2 className="text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-6xl">
            Ready to Transform Your
            <span className="block">WhatsApp Business?</span>
          </h2>
          
          {/* Subtitle */}
          <p className="mt-6 text-xl leading-8 text-white/90">
            Join thousands of businesses already using AI to automate customer support, 
            increase sales, and provide exceptional customer experiences.
          </p>
          
          {/* Benefits */}
          <div className="mt-12 grid grid-cols-1 gap-6 sm:grid-cols-3">
            {benefits.map((benefit, index) => (
              <div key={benefit.title} className="flex flex-col items-center text-center">
                <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-white/10 text-white">
                  <benefit.icon className="h-6 w-6" />
                </div>
                <h3 className="mt-4 text-lg font-semibold text-white">
                  {benefit.title}
                </h3>
                <p className="mt-2 text-sm text-white/80">
                  {benefit.description}
                </p>
              </div>
            ))}
          </div>
          
          {/* CTA Buttons */}
          <div className="mt-12 flex flex-col items-center justify-center gap-4 sm:flex-row sm:gap-6">
            <Link href="/register">
              <Button 
                size="lg" 
                variant="secondary"
                className="group w-full bg-white text-whatsapp-green hover:bg-white/90 sm:w-auto"
              >
                Start Your Free Trial
                <ArrowRight className="ml-2 h-4 w-4 transition-transform group-hover:translate-x-1" />
              </Button>
            </Link>
            <Link href="/contact">
              <Button 
                size="lg" 
                variant="outline"
                className="w-full border-white/30 bg-transparent text-white hover:bg-white/10 sm:w-auto"
              >
                Talk to Sales
              </Button>
            </Link>
          </div>
          
          {/* Trust indicators */}
          <div className="mt-8 flex flex-wrap items-center justify-center gap-6 text-sm text-white/80">
            <div className="flex items-center gap-2">
              <MessageCircle className="h-4 w-4" />
              <span>No credit card required</span>
            </div>
            <div className="flex items-center gap-2">
              <Shield className="h-4 w-4" />
              <span>Cancel anytime</span>
            </div>
            <div className="flex items-center gap-2">
              <Star className="h-4 w-4" />
              <span>4.9/5 customer rating</span>
            </div>
          </div>
        </div>
        
        {/* Feature list */}
        <div className="mt-20 rounded-2xl border border-white/20 bg-white/5 p-8 backdrop-blur-sm">
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
            <div>
              <h3 className="text-2xl font-bold text-white">
                Everything you need to succeed
              </h3>
              <p className="mt-4 text-white/80">
                Our comprehensive platform includes all the tools and features 
                you need to transform your WhatsApp into a powerful business asset.
              </p>
            </div>
            
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {features.map((feature, index) => (
                <div key={feature} className="flex items-center space-x-3">
                  <div className="flex h-6 w-6 items-center justify-center rounded-full bg-white/20">
                    <div className="h-2 w-2 rounded-full bg-white" />
                  </div>
                  <span className="text-sm text-white/90">{feature}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
        
        {/* Final CTA */}
        <div className="mt-16 text-center">
          <div className="inline-flex items-center rounded-full border border-white/20 bg-white/10 px-6 py-3 text-sm font-medium text-white backdrop-blur-sm">
            <Zap className="mr-2 h-4 w-4" />
            Limited time: Get 2 months free with annual plans
          </div>
        </div>
      </div>
    </section>
  );
}