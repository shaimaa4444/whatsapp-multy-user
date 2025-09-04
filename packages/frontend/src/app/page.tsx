import { Metadata } from 'next';
import { Hero } from '@/components/sections/hero';
import { Features } from '@/components/sections/features';
import { Pricing } from '@/components/sections/pricing';
import { Testimonials } from '@/components/sections/testimonials';
import { CTA } from '@/components/sections/cta';

export const metadata: Metadata = {
  title: 'Home',
  description: 'Transform your WhatsApp into an intelligent customer support system with AI-powered responses, file processing, and advanced analytics.',
};

export default function HomePage() {
  return (
    <>
      <Hero />
      <Features />
      <Pricing />
      <Testimonials />
      <CTA />
    </>
  );
}