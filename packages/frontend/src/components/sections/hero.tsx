'use client';

import React from 'react';
import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { ArrowRight, MessageCircle, Zap, Shield, BarChart3, Play } from 'lucide-react';
import { cn } from '@/lib/utils';

const features = [
  {
    icon: MessageCircle,
    title: 'Smart Conversations',
    description: 'AI-powered responses that understand context and intent'
  },
  {
    icon: Zap,
    title: 'Lightning Fast',
    description: 'Instant responses with sub-second processing times'
  },
  {
    icon: Shield,
    title: 'Enterprise Security',
    description: 'End-to-end encryption and GDPR compliance'
  },
  {
    icon: BarChart3,
    title: 'Advanced Analytics',
    description: 'Detailed insights and performance metrics'
  }
];

const stats = [
  { label: 'Active Users', value: '50K+' },
  { label: 'Messages Processed', value: '10M+' },
  { label: 'Response Time', value: '<1s' },
  { label: 'Uptime', value: '99.9%' }
];

export function Hero() {
  return (
    <section className="relative overflow-hidden bg-background">
      {/* Background gradient */}
      <div className="absolute inset-0 bg-gradient-to-br from-whatsapp-green/5 via-background to-whatsapp-green/10" />
      
      {/* Grid pattern */}
      <div className="absolute inset-0 bg-grid-pattern opacity-5" />
      
      <div className="relative mx-auto max-w-7xl px-6 py-24 sm:py-32 lg:px-8 lg:py-40">
        <div className="mx-auto max-w-4xl text-center">
          {/* Badge */}
          <div className="mb-8 inline-flex items-center rounded-full border border-whatsapp-green/20 bg-whatsapp-green/10 px-4 py-2 text-sm font-medium text-whatsapp-green">
            <Zap className="mr-2 h-4 w-4" />
            New: Advanced AI Models Available
          </div>
          
          {/* Main heading */}
          <h1 className="text-4xl font-bold tracking-tight text-foreground sm:text-6xl lg:text-7xl">
            Transform Your
            <span className="bg-gradient-to-r from-whatsapp-green to-whatsapp-green/80 bg-clip-text text-transparent">
              {' '}WhatsApp{' '}
            </span>
            into an AI Powerhouse
          </h1>
          
          {/* Subtitle */}
          <p className="mt-6 text-lg leading-8 text-muted-foreground sm:text-xl">
            Automate customer support, boost engagement, and scale your business with 
            intelligent WhatsApp AI that understands your customers and responds like a human.
          </p>
          
          {/* CTA Buttons */}
          <div className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row sm:gap-6">
            <Link href="/register">
              <Button size="lg" className="group w-full sm:w-auto">
                Start Free Trial
                <ArrowRight className="ml-2 h-4 w-4 transition-transform group-hover:translate-x-1" />
              </Button>
            </Link>
            <Button variant="outline" size="lg" className="group w-full sm:w-auto">
              <Play className="mr-2 h-4 w-4" />
              Watch Demo
            </Button>
          </div>
          
          {/* Trust indicators */}
          <div className="mt-8 flex flex-wrap items-center justify-center gap-6 text-sm text-muted-foreground">
            <div className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-whatsapp-green" />
              <span>SOC 2 Compliant</span>
            </div>
            <div className="flex items-center gap-2">
              <MessageCircle className="h-4 w-4 text-whatsapp-green" />
              <span>WhatsApp Business API</span>
            </div>
            <div className="flex items-center gap-2">
              <Zap className="h-4 w-4 text-whatsapp-green" />
              <span>99.9% Uptime SLA</span>
            </div>
          </div>
        </div>
        
        {/* Feature cards */}
        <div className="mt-20 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((feature, index) => (
            <div
              key={feature.title}
              className={cn(
                "group relative rounded-2xl border bg-card p-6 transition-all duration-300 hover:shadow-lg hover:shadow-whatsapp-green/10",
                "hover:border-whatsapp-green/30 hover:-translate-y-1"
              )}
            >
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-whatsapp-green/10 text-whatsapp-green group-hover:bg-whatsapp-green group-hover:text-white transition-colors">
                <feature.icon className="h-6 w-6" />
              </div>
              <h3 className="mt-4 text-lg font-semibold text-foreground">
                {feature.title}
              </h3>
              <p className="mt-2 text-sm text-muted-foreground">
                {feature.description}
              </p>
            </div>
          ))}
        </div>
        
        {/* Stats */}
        <div className="mt-20 border-t border-border pt-16">
          <div className="grid grid-cols-2 gap-8 sm:grid-cols-4">
            {stats.map((stat, index) => (
              <div key={stat.label} className="text-center">
                <div className="text-3xl font-bold text-whatsapp-green sm:text-4xl">
                  {stat.value}
                </div>
                <div className="mt-2 text-sm text-muted-foreground">
                  {stat.label}
                </div>
              </div>
            ))}
          </div>
        </div>
        
        {/* Demo preview */}
        <div className="mt-20">
          <div className="relative mx-auto max-w-4xl">
            <div className="relative rounded-2xl border bg-card p-2 shadow-2xl">
              <div className="aspect-video rounded-lg bg-gradient-to-br from-whatsapp-green/20 to-whatsapp-green/5 flex items-center justify-center">
                <div className="text-center">
                  <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-whatsapp-green/20">
                    <Play className="h-8 w-8 text-whatsapp-green" />
                  </div>
                  <p className="text-lg font-medium text-foreground">Interactive Demo</p>
                  <p className="text-sm text-muted-foreground">See WhatsApp AI in action</p>
                </div>
              </div>
            </div>
            
            {/* Floating elements */}
            <div className="absolute -left-4 top-1/4 hidden lg:block">
              <div className="rounded-lg border bg-card p-3 shadow-lg">
                <div className="flex items-center space-x-2">
                  <div className="h-2 w-2 rounded-full bg-green-500"></div>
                  <span className="text-xs font-medium">AI Online</span>
                </div>
              </div>
            </div>
            
            <div className="absolute -right-4 top-3/4 hidden lg:block">
              <div className="rounded-lg border bg-card p-3 shadow-lg">
                <div className="flex items-center space-x-2">
                  <MessageCircle className="h-4 w-4 text-whatsapp-green" />
                  <span className="text-xs font-medium">1.2k messages/min</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}