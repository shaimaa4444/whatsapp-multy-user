'use client';

import React from 'react';
import { 
  MessageCircle, 
  Brain, 
  Zap, 
  Shield, 
  BarChart3, 
  Users, 
  FileText, 
  Headphones,
  Globe,
  Clock,
  Smartphone,
  Bot
} from 'lucide-react';
import { cn } from '@/lib/utils';

const mainFeatures = [
  {
    icon: Brain,
    title: 'Advanced AI Engine',
    description: 'Powered by GPT-4 and custom models trained specifically for WhatsApp conversations.',
    features: [
      'Natural language understanding',
      'Context-aware responses',
      'Multi-language support',
      'Sentiment analysis'
    ]
  },
  {
    icon: MessageCircle,
    title: 'Smart Automation',
    description: 'Automate repetitive tasks and provide instant responses 24/7.',
    features: [
      'Auto-reply to common questions',
      'Lead qualification',
      'Appointment scheduling',
      'Order processing'
    ]
  },
  {
    icon: BarChart3,
    title: 'Analytics & Insights',
    description: 'Comprehensive analytics to understand your customers and optimize performance.',
    features: [
      'Conversation analytics',
      'Customer satisfaction metrics',
      'Response time tracking',
      'Revenue attribution'
    ]
  }
];

const additionalFeatures = [
  {
    icon: Shield,
    title: 'Enterprise Security',
    description: 'Bank-grade security with end-to-end encryption'
  },
  {
    icon: Zap,
    title: 'Lightning Fast',
    description: 'Sub-second response times for real-time conversations'
  },
  {
    icon: Users,
    title: 'Team Collaboration',
    description: 'Seamless handoff between AI and human agents'
  },
  {
    icon: FileText,
    title: 'Document Processing',
    description: 'AI can read and process PDFs, images, and documents'
  },
  {
    icon: Headphones,
    title: '24/7 Support',
    description: 'Round-the-clock customer support and monitoring'
  },
  {
    icon: Globe,
    title: 'Global Reach',
    description: 'Support for 100+ languages and regional customization'
  },
  {
    icon: Clock,
    title: 'Smart Scheduling',
    description: 'Intelligent appointment booking and calendar integration'
  },
  {
    icon: Smartphone,
    title: 'Mobile Optimized',
    description: 'Perfect experience across all devices and platforms'
  },
  {
    icon: Bot,
    title: 'Custom Workflows',
    description: 'Build custom automation workflows without coding'
  }
];

const integrations = [
  { name: 'Salesforce', logo: '🔗' },
  { name: 'HubSpot', logo: '🔗' },
  { name: 'Shopify', logo: '🔗' },
  { name: 'Stripe', logo: '🔗' },
  { name: 'Zapier', logo: '🔗' },
  { name: 'Slack', logo: '🔗' },
  { name: 'Google Calendar', logo: '🔗' },
  { name: 'Microsoft Teams', logo: '🔗' }
];

export function Features() {
  return (
    <section id="features" className="py-24 sm:py-32">
      <div className="mx-auto max-w-7xl px-6 lg:px-8">
        {/* Section header */}
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-base font-semibold leading-7 text-whatsapp-green">
            Powerful Features
          </h2>
          <p className="mt-2 text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Everything you need to scale your WhatsApp business
          </p>
          <p className="mt-6 text-lg leading-8 text-muted-foreground">
            From AI-powered conversations to advanced analytics, our platform provides 
            all the tools you need to transform your WhatsApp into a business powerhouse.
          </p>
        </div>

        {/* Main features */}
        <div className="mt-20 grid grid-cols-1 gap-12 lg:grid-cols-3">
          {mainFeatures.map((feature, index) => (
            <div key={feature.title} className="relative">
              <div className="flex h-16 w-16 items-center justify-center rounded-xl bg-whatsapp-green/10 text-whatsapp-green">
                <feature.icon className="h-8 w-8" />
              </div>
              <h3 className="mt-6 text-xl font-semibold text-foreground">
                {feature.title}
              </h3>
              <p className="mt-4 text-muted-foreground">
                {feature.description}
              </p>
              <ul className="mt-6 space-y-2">
                {feature.features.map((item, itemIndex) => (
                  <li key={itemIndex} className="flex items-center text-sm text-muted-foreground">
                    <div className="mr-3 h-1.5 w-1.5 rounded-full bg-whatsapp-green" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        {/* Additional features grid */}
        <div className="mt-24">
          <h3 className="text-center text-2xl font-bold text-foreground mb-12">
            And much more...
          </h3>
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {additionalFeatures.map((feature, index) => (
              <div
                key={feature.title}
                className={cn(
                  "group relative rounded-xl border bg-card p-6 transition-all duration-300",
                  "hover:shadow-lg hover:shadow-whatsapp-green/10 hover:border-whatsapp-green/30"
                )}
              >
                <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-whatsapp-green/10 text-whatsapp-green group-hover:bg-whatsapp-green group-hover:text-white transition-colors">
                  <feature.icon className="h-6 w-6" />
                </div>
                <h4 className="mt-4 text-lg font-semibold text-foreground">
                  {feature.title}
                </h4>
                <p className="mt-2 text-sm text-muted-foreground">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>

        {/* Integrations */}
        <div className="mt-24">
          <div className="text-center">
            <h3 className="text-2xl font-bold text-foreground">
              Seamless Integrations
            </h3>
            <p className="mt-4 text-muted-foreground">
              Connect with your favorite tools and platforms
            </p>
          </div>
          
          <div className="mt-12 grid grid-cols-2 gap-6 sm:grid-cols-4 lg:grid-cols-8">
            {integrations.map((integration, index) => (
              <div
                key={integration.name}
                className="group flex flex-col items-center justify-center rounded-lg border bg-card p-4 transition-all duration-300 hover:shadow-md hover:border-whatsapp-green/30"
              >
                <div className="text-2xl mb-2">{integration.logo}</div>
                <span className="text-xs font-medium text-muted-foreground group-hover:text-foreground transition-colors">
                  {integration.name}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Feature showcase */}
        <div className="mt-24 rounded-2xl border bg-gradient-to-r from-whatsapp-green/5 to-whatsapp-green/10 p-8 lg:p-12">
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-2 lg:gap-16">
            <div>
              <h3 className="text-2xl font-bold text-foreground">
                See it in action
              </h3>
              <p className="mt-4 text-muted-foreground">
                Watch how our AI transforms customer conversations into meaningful 
                business outcomes with intelligent automation and human-like responses.
              </p>
              <div className="mt-8 space-y-4">
                <div className="flex items-center space-x-3">
                  <div className="flex h-8 w-8 items-center justify-center rounded-full bg-whatsapp-green text-white text-sm font-medium">
                    1
                  </div>
                  <span className="text-sm font-medium text-foreground">
                    Customer sends a message
                  </span>
                </div>
                <div className="flex items-center space-x-3">
                  <div className="flex h-8 w-8 items-center justify-center rounded-full bg-whatsapp-green text-white text-sm font-medium">
                    2
                  </div>
                  <span className="text-sm font-medium text-foreground">
                    AI analyzes intent and context
                  </span>
                </div>
                <div className="flex items-center space-x-3">
                  <div className="flex h-8 w-8 items-center justify-center rounded-full bg-whatsapp-green text-white text-sm font-medium">
                    3
                  </div>
                  <span className="text-sm font-medium text-foreground">
                    Intelligent response generated
                  </span>
                </div>
                <div className="flex items-center space-x-3">
                  <div className="flex h-8 w-8 items-center justify-center rounded-full bg-whatsapp-green text-white text-sm font-medium">
                    4
                  </div>
                  <span className="text-sm font-medium text-foreground">
                    Action taken or human handoff
                  </span>
                </div>
              </div>
            </div>
            
            <div className="relative">
              <div className="aspect-square rounded-xl bg-card border p-6">
                <div className="h-full flex items-center justify-center">
                  <div className="text-center">
                    <MessageCircle className="mx-auto h-16 w-16 text-whatsapp-green mb-4" />
                    <p className="text-lg font-medium text-foreground">Interactive Demo</p>
                    <p className="text-sm text-muted-foreground mt-2">
                      Experience the power of AI conversations
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}