import type { Metadata } from 'next';
import { Inter, Cairo } from 'next/font/google';
import '../styles/globals.css';
import { ThemeProvider } from '@/components/providers/theme-provider';
import { AuthProvider } from '@/components/providers/auth-provider';
import { Toaster } from '@/components/ui/toaster';
import { cn } from '@/lib/utils';
import { Header } from '@/components/layout/header';
import { Footer } from '@/components/layout/footer';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  display: 'swap',
});

const cairo = Cairo({
  subsets: ['arabic'],
  variable: '--font-cairo',
  display: 'swap',
});

export const metadata: Metadata = {
  title: {
    default: 'WhatsApp AI SaaS - Intelligent Customer Support',
    template: '%s | WhatsApp AI SaaS',
  },
  description: 'Transform your WhatsApp into an intelligent customer support system with AI-powered responses, file processing, and advanced analytics.',
  keywords: [
    'WhatsApp',
    'AI',
    'Customer Support',
    'Chatbot',
    'SaaS',
    'Automation',
    'Business',
    'Communication',
  ],
  authors: [{ name: 'WhatsApp AI SaaS Team' }],
  creator: 'WhatsApp AI SaaS',
  publisher: 'WhatsApp AI SaaS',
  formatDetection: {
    email: false,
    address: false,
    telephone: false,
  },
  metadataBase: new URL(process.env.NEXT_PUBLIC_APP_URL || 'http://localhost:3000'),
  alternates: {
    canonical: '/',
  },
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: process.env.NEXT_PUBLIC_APP_URL || 'http://localhost:3000',
    siteName: 'WhatsApp AI SaaS',
    title: 'WhatsApp AI SaaS - Intelligent Customer Support',
    description: 'Transform your WhatsApp into an intelligent customer support system with AI-powered responses.',
    images: [
      {
        url: '/images/og-image.png',
        width: 1200,
        height: 630,
        alt: 'WhatsApp AI SaaS',
      },
    ],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'WhatsApp AI SaaS - Intelligent Customer Support',
    description: 'Transform your WhatsApp into an intelligent customer support system with AI-powered responses.',
    images: ['/images/og-image.png'],
    creator: '@whatsappaisaas',
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      'max-video-preview': -1,
      'max-image-preview': 'large',
      'max-snippet': -1,
    },
  },
  verification: {
    google: process.env.NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION,
  },
};

interface RootLayoutProps {
  children: React.ReactNode;
}

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="icon" href="/favicon.ico" />
        <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png" />
        <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png" />
        <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png" />
        <link rel="manifest" href="/site.webmanifest" />
        <meta name="theme-color" content="#25D366" />
        <meta name="msapplication-TileColor" content="#25D366" />
      </head>
      <body
        className={cn(
          'min-h-screen bg-background font-sans antialiased',
          inter.variable,
          cairo.variable
        )}
      >
        <ThemeProvider
          attribute="class"
          defaultTheme="light"
          enableSystem
          disableTransitionOnChange
        >
          <AuthProvider>
            <div className="flex min-h-screen flex-col">
              <Header />
              <main className="flex-1">
                {children}
              </main>
              <Footer />
            </div>
            <Toaster />
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}