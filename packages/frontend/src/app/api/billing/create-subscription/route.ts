import { NextRequest, NextResponse } from 'next/server';
import Stripe from 'stripe';
import { headers } from 'next/headers';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2024-06-20',
});

export async function POST(request: NextRequest) {
  try {
    const { planId, billingCycle } = await request.json();

    // Get user from session/auth (implement based on your auth system)
    // For now, we'll use a mock user ID
    const userId = 'user_123'; // Replace with actual user ID from auth
    const userEmail = 'user@example.com'; // Replace with actual user email

    // Define price IDs for different plans
    const priceIds: Record<string, { monthly: string; yearly: string }> = {
      starter: {
        monthly: 'price_starter_monthly',
        yearly: 'price_starter_yearly',
      },
      professional: {
        monthly: 'price_professional_monthly',
        yearly: 'price_professional_yearly',
      },
      enterprise: {
        monthly: 'price_enterprise_monthly',
        yearly: 'price_enterprise_yearly',
      },
    };

    const priceId = priceIds[planId]?.[billingCycle];
    if (!priceId) {
      return NextResponse.json(
        { error: 'Invalid plan or billing cycle' },
        { status: 400 }
      );
    }

    // Check if customer exists
    let customer;
    const existingCustomers = await stripe.customers.list({
      email: userEmail,
      limit: 1,
    });

    if (existingCustomers.data.length > 0) {
      customer = existingCustomers.data[0];
    } else {
      // Create new customer
      customer = await stripe.customers.create({
        email: userEmail,
        metadata: {
          userId: userId,
        },
      });
    }

    // Create subscription
    const subscription = await stripe.subscriptions.create({
      customer: customer.id,
      items: [
        {
          price: priceId,
        },
      ],
      payment_behavior: 'default_incomplete',
      payment_settings: {
        save_default_payment_method: 'on_subscription',
      },
      expand: ['latest_invoice.payment_intent'],
      metadata: {
        userId: userId,
        planId: planId,
        billingCycle: billingCycle,
      },
    });

    const invoice = subscription.latest_invoice as Stripe.Invoice;
    const paymentIntent = invoice.payment_intent as Stripe.PaymentIntent;

    return NextResponse.json({
      subscriptionId: subscription.id,
      clientSecret: paymentIntent.client_secret,
      customerId: customer.id,
    });
  } catch (error) {
    console.error('Error creating subscription:', error);
    return NextResponse.json(
      { error: 'Failed to create subscription' },
      { status: 500 }
    );
  }
}