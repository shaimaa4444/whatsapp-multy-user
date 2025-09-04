'use client';

import React from 'react';
import { Star, Quote } from 'lucide-react';
import { cn } from '@/lib/utils';

const testimonials = [
  {
    name: 'Sarah Johnson',
    role: 'CEO',
    company: 'TechStart Inc.',
    image: '/images/testimonials/sarah.jpg',
    content: 'WhatsApp AI has transformed our customer support. We\'ve reduced response time by 90% and increased customer satisfaction significantly. The AI understands context perfectly and provides human-like responses.',
    rating: 5,
    metrics: {
      improvement: '90% faster responses',
      satisfaction: '4.8/5 customer rating'
    }
  },
  {
    name: 'Ahmed Al-Rashid',
    role: 'Marketing Director',
    company: 'E-Commerce Plus',
    image: '/images/testimonials/ahmed.jpg',
    content: 'The automation capabilities are incredible. Our sales team can now focus on closing deals while the AI handles initial inquiries and lead qualification. ROI was positive within the first month.',
    rating: 5,
    metrics: {
      improvement: '300% more leads qualified',
      satisfaction: 'ROI positive in 30 days'
    }
  },
  {
    name: 'Maria Rodriguez',
    role: 'Operations Manager',
    company: 'Global Services Ltd.',
    image: '/images/testimonials/maria.jpg',
    content: 'Managing customer inquiries across multiple time zones was a nightmare. Now our AI provides 24/7 support in multiple languages. Our customers love the instant responses.',
    rating: 5,
    metrics: {
      improvement: '24/7 availability',
      satisfaction: '15 languages supported'
    }
  },
  {
    name: 'David Chen',
    role: 'Founder',
    company: 'StartupHub',
    image: '/images/testimonials/david.jpg',
    content: 'As a startup, we needed enterprise-level customer support without the enterprise budget. WhatsApp AI gave us exactly that. The setup was incredibly easy and the results were immediate.',
    rating: 5,
    metrics: {
      improvement: '80% cost reduction',
      satisfaction: '5-minute setup'
    }
  },
  {
    name: 'Lisa Thompson',
    role: 'Customer Success Manager',
    company: 'RetailPro',
    image: '/images/testimonials/lisa.jpg',
    content: 'The analytics and insights we get from WhatsApp AI are game-changing. We can see exactly what our customers need and optimize our responses accordingly. It\'s like having a crystal ball.',
    rating: 5,
    metrics: {
      improvement: '40% better insights',
      satisfaction: '95% accuracy rate'
    }
  },
  {
    name: 'Michael Brown',
    role: 'IT Director',
    company: 'Enterprise Solutions',
    image: '/images/testimonials/michael.jpg',
    content: 'Security was our biggest concern, but WhatsApp AI exceeded all our expectations. The enterprise-grade security features and compliance certifications gave us complete peace of mind.',
    rating: 5,
    metrics: {
      improvement: 'SOC 2 compliant',
      satisfaction: 'Zero security incidents'
    }
  }
];

const stats = [
  {
    value: '10,000+',
    label: 'Happy Customers',
    description: 'Businesses trust our platform'
  },
  {
    value: '50M+',
    label: 'Messages Processed',
    description: 'AI conversations handled'
  },
  {
    value: '99.9%',
    label: 'Uptime',
    description: 'Reliable service guarantee'
  },
  {
    value: '4.9/5',
    label: 'Customer Rating',
    description: 'Average satisfaction score'
  }
];

const companies = [
  { name: 'TechCorp', logo: '🏢' },
  { name: 'StartupHub', logo: '🚀' },
  { name: 'E-Commerce Plus', logo: '🛒' },
  { name: 'Global Services', logo: '🌍' },
  { name: 'RetailPro', logo: '🏪' },
  { name: 'Enterprise Solutions', logo: '💼' }
];

export function Testimonials() {
  return (
    <section id="testimonials" className="py-24 sm:py-32 bg-muted/30">
      <div className="mx-auto max-w-7xl px-6 lg:px-8">
        {/* Section header */}
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-base font-semibold leading-7 text-whatsapp-green">
            Testimonials
          </h2>
          <p className="mt-2 text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Loved by businesses worldwide
          </p>
          <p className="mt-6 text-lg leading-8 text-muted-foreground">
            See how companies are transforming their customer experience with WhatsApp AI
          </p>
        </div>

        {/* Stats */}
        <div className="mt-16 grid grid-cols-2 gap-8 sm:grid-cols-4">
          {stats.map((stat, index) => (
            <div key={stat.label} className="text-center">
              <div className="text-3xl font-bold text-whatsapp-green sm:text-4xl">
                {stat.value}
              </div>
              <div className="mt-2 text-sm font-medium text-foreground">
                {stat.label}
              </div>
              <div className="mt-1 text-xs text-muted-foreground">
                {stat.description}
              </div>
            </div>
          ))}
        </div>

        {/* Testimonials grid */}
        <div className="mt-20 grid grid-cols-1 gap-8 lg:grid-cols-2 xl:grid-cols-3">
          {testimonials.map((testimonial, index) => (
            <div
              key={testimonial.name}
              className={cn(
                "relative rounded-2xl border bg-card p-8 transition-all duration-300",
                "hover:shadow-lg hover:shadow-whatsapp-green/10 hover:border-whatsapp-green/30",
                index === 1 && "xl:col-span-1 xl:row-span-1" // Featured testimonial
              )}
            >
              {/* Quote icon */}
              <div className="absolute top-6 right-6">
                <Quote className="h-6 w-6 text-whatsapp-green/30" />
              </div>
              
              {/* Rating */}
              <div className="flex items-center space-x-1">
                {[...Array(testimonial.rating)].map((_, i) => (
                  <Star key={i} className="h-4 w-4 fill-yellow-400 text-yellow-400" />
                ))}
              </div>
              
              {/* Content */}
              <blockquote className="mt-4 text-foreground">
                "{testimonial.content}"
              </blockquote>
              
              {/* Metrics */}
              <div className="mt-6 grid grid-cols-1 gap-2 text-sm">
                <div className="flex items-center justify-between rounded-lg bg-whatsapp-green/5 px-3 py-2">
                  <span className="text-muted-foreground">Improvement:</span>
                  <span className="font-medium text-whatsapp-green">
                    {testimonial.metrics.improvement}
                  </span>
                </div>
                <div className="flex items-center justify-between rounded-lg bg-whatsapp-green/5 px-3 py-2">
                  <span className="text-muted-foreground">Result:</span>
                  <span className="font-medium text-whatsapp-green">
                    {testimonial.metrics.satisfaction}
                  </span>
                </div>
              </div>
              
              {/* Author */}
              <div className="mt-6 flex items-center space-x-3">
                <div className="h-12 w-12 rounded-full bg-gradient-to-br from-whatsapp-green to-whatsapp-green/80 flex items-center justify-center text-white font-medium">
                  {testimonial.name.split(' ').map(n => n[0]).join('')}
                </div>
                <div>
                  <div className="font-medium text-foreground">
                    {testimonial.name}
                  </div>
                  <div className="text-sm text-muted-foreground">
                    {testimonial.role} at {testimonial.company}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Featured testimonial */}
        <div className="mt-16 rounded-2xl border bg-gradient-to-r from-whatsapp-green/5 to-whatsapp-green/10 p-8 lg:p-12">
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-2 lg:gap-16">
            <div>
              <div className="flex items-center space-x-1 mb-4">
                {[...Array(5)].map((_, i) => (
                  <Star key={i} className="h-5 w-5 fill-yellow-400 text-yellow-400" />
                ))}
              </div>
              <blockquote className="text-xl font-medium text-foreground">
                "WhatsApp AI didn't just improve our customer service – it revolutionized our entire business model. 
                We went from reactive support to proactive customer engagement."
              </blockquote>
              <div className="mt-6 flex items-center space-x-4">
                <div className="h-16 w-16 rounded-full bg-gradient-to-br from-whatsapp-green to-whatsapp-green/80 flex items-center justify-center text-white text-lg font-medium">
                  JD
                </div>
                <div>
                  <div className="font-semibold text-foreground text-lg">
                    John Davis
                  </div>
                  <div className="text-muted-foreground">
                    CEO, Innovation Labs
                  </div>
                </div>
              </div>
            </div>
            
            <div className="grid grid-cols-2 gap-6">
              <div className="text-center">
                <div className="text-3xl font-bold text-whatsapp-green">
                  500%
                </div>
                <div className="text-sm text-muted-foreground mt-1">
                  Increase in customer engagement
                </div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-bold text-whatsapp-green">
                  $2M+
                </div>
                <div className="text-sm text-muted-foreground mt-1">
                  Additional revenue generated
                </div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-bold text-whatsapp-green">
                  85%
                </div>
                <div className="text-sm text-muted-foreground mt-1">
                  Reduction in support costs
                </div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-bold text-whatsapp-green">
                  24/7
                </div>
                <div className="text-sm text-muted-foreground mt-1">
                  Automated customer support
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Trusted by companies */}
        <div className="mt-20">
          <div className="text-center">
            <h3 className="text-lg font-semibold text-foreground">
              Trusted by innovative companies
            </h3>
          </div>
          
          <div className="mt-8 grid grid-cols-3 gap-6 sm:grid-cols-6">
            {companies.map((company, index) => (
              <div
                key={company.name}
                className="flex flex-col items-center justify-center rounded-lg border bg-card p-4 transition-all duration-300 hover:shadow-md hover:border-whatsapp-green/30"
              >
                <div className="text-2xl mb-2">{company.logo}</div>
                <span className="text-xs font-medium text-muted-foreground">
                  {company.name}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}